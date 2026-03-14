"""
REST API routes for managing FL experiments.
"""
import asyncio
import threading
import time
from typing import List, Optional, Dict
from datetime import datetime
import logging

from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from sqlalchemy.orm import Session

import sys, os as _os
sys.path.insert(0, _os.path.join(_os.path.dirname(__file__), '..'))
from db import get_db, Experiment, RoundMetric, FinalResult, ClientDataStat
from api.schemas import (
    ExperimentCreate, ExperimentResponse, RoundMetricResponse,
    FinalResultResponse, ClientDataStatResponse, ExperimentDetailResponse,
    StatusResponse, PredictRequest, PredictResponse
)

logger = logging.getLogger(__name__)
router = APIRouter()

# In-memory store for active experiment progress (replace with Redis in prod)
_active_experiments: Dict[int, Dict] = {}


def run_fl_experiment(experiment_id: int, config: dict, db_url: str):
    """Background task: run FL training and persist results."""
    from sqlalchemy import create_engine
    from sqlalchemy.orm import sessionmaker
    from db.models import Base, Experiment as ExpModel, RoundMetric as RMModel
    from db.models import FinalResult as FRModel, ClientDataStat as CDSModel
    from fl.server import FLServer

    engine = create_engine(db_url, connect_args={"check_same_thread": False} if "sqlite" in db_url else {})
    DBSession = sessionmaker(bind=engine)
    db = DBSession()

    try:
        exp = db.query(ExpModel).filter(ExpModel.id == experiment_id).first()
        if not exp:
            return

        exp.status = "running"
        db.commit()

        _active_experiments[experiment_id] = {"status": "running", "round": 0, "total_rounds": config["num_rounds"]}

        def progress_callback(event: dict):
            if event.get("type") == "round_complete":
                _active_experiments[experiment_id]["round"] = event["round"]
                metrics = event["metrics"]
                # Save round to DB
                rm = RMModel(
                    experiment_id=experiment_id,
                    round_number=metrics["round"],
                    global_loss=metrics["global_loss"],
                    global_accuracy=metrics["global_accuracy"],
                    global_f1=metrics["global_f1"],
                    client_losses=metrics["client_losses"],
                    client_accuracies=metrics["client_accuracies"],
                    aggregation_time=metrics["aggregation_time"],
                )
                db.add(rm)
                db.commit()

        server = FLServer(
            model_name=config["model_name"],
            num_clients=config["num_clients"],
            num_rounds=config["num_rounds"],
            split_type=config["data_split"],
            learning_rate=config["learning_rate"],
            batch_size=config["batch_size"],
            local_epochs=config["local_epochs"],
            privacy_enabled=config["privacy_enabled"],
            noise_multiplier=config.get("noise_multiplier", 1.1),
            max_grad_norm=config.get("max_grad_norm", 1.0),
            delta=config.get("delta", 1e-5),
            max_train_samples=config.get("max_train_samples", 5000),
        )

        # Save client data stats
        for stat in server.data_stats:
            cds = CDSModel(
                experiment_id=experiment_id,
                client_id=stat["client_id"],
                class_distribution=stat["class_distribution"],
                total_samples=stat["total_samples"],
                split_type=config["data_split"],
            )
            db.add(cds)
        db.commit()

        # Run training
        summary = server.run(progress_callback=progress_callback)

        # Save final results
        final = summary["final"]
        per_class = final.get("per_class", {})
        precision_macro = per_class.get("macro avg", {}).get("precision")
        recall_macro = per_class.get("macro avg", {}).get("recall")

        fr = FRModel(
            experiment_id=experiment_id,
            accuracy=final["accuracy"],
            f1_macro=final["f1_macro"],
            f1_weighted=final["f1_weighted"],
            precision_macro=precision_macro,
            recall_macro=recall_macro,
            per_class_metrics=per_class,
            confusion_matrix=final["confusion_matrix"],
            comparison_type="federated_dp" if config["privacy_enabled"] else "federated",
            total_training_time=summary["total_time"],
        )
        db.add(fr)

        exp.status = "completed"
        exp.completed_at = datetime.utcnow()
        db.commit()

        _active_experiments[experiment_id]["status"] = "completed"
        logger.info(f"Experiment {experiment_id} completed successfully.")

    except Exception as e:
        logger.error(f"Experiment {experiment_id} failed: {e}", exc_info=True)
        exp = db.query(ExpModel).filter(ExpModel.id == experiment_id).first()
        if exp:
            exp.status = "failed"
            db.commit()
        _active_experiments[experiment_id] = {"status": "failed", "error": str(e)}
    finally:
        db.close()


@router.post("/experiments", response_model=ExperimentResponse, status_code=201)
def create_experiment(payload: ExperimentCreate, background_tasks: BackgroundTasks, db: Session = Depends(get_db)):
    """Create and start a new FL experiment."""
    import os
    exp = Experiment(
        name=payload.name,
        description=payload.description,
        num_clients=payload.num_clients,
        num_rounds=payload.num_rounds,
        data_split=payload.data_split,
        privacy_enabled=payload.privacy_enabled,
        epsilon=payload.epsilon,
        delta=payload.delta,
        noise_multiplier=payload.noise_multiplier,
        max_grad_norm=payload.max_grad_norm,
        model_name=payload.model_name,
        learning_rate=payload.learning_rate,
        batch_size=payload.batch_size,
        local_epochs=payload.local_epochs,
        status="pending",
        config=payload.dict(),
    )
    db.add(exp)
    db.commit()
    db.refresh(exp)

    db_url = os.getenv("DATABASE_URL", "sqlite:///./federated_ml.db")
    config = payload.dict()
    config["max_train_samples"] = payload.max_train_samples

    # Run in background thread (not blocking)
    thread = threading.Thread(
        target=run_fl_experiment,
        args=(exp.id, config, db_url),
        daemon=True,
    )
    thread.start()

    return exp


@router.get("/experiments", response_model=List[ExperimentResponse])
def list_experiments(skip: int = 0, limit: int = 50, db: Session = Depends(get_db)):
    return db.query(Experiment).order_by(Experiment.created_at.desc()).offset(skip).limit(limit).all()


@router.get("/experiments/{experiment_id}", response_model=ExperimentDetailResponse)
def get_experiment(experiment_id: int, db: Session = Depends(get_db)):
    exp = db.query(Experiment).filter(Experiment.id == experiment_id).first()
    if not exp:
        raise HTTPException(status_code=404, detail="Experiment not found")

    rounds = db.query(RoundMetric).filter(
        RoundMetric.experiment_id == experiment_id
    ).order_by(RoundMetric.round_number).all()

    final = db.query(FinalResult).filter(FinalResult.experiment_id == experiment_id).first()
    stats = db.query(ClientDataStat).filter(ClientDataStat.experiment_id == experiment_id).all()

    return ExperimentDetailResponse(
        experiment=exp,
        rounds=rounds,
        final_result=final,
        client_stats=stats,
    )


@router.get("/experiments/{experiment_id}/progress")
def get_progress(experiment_id: int, db: Session = Depends(get_db)):
    """Get live progress for a running experiment."""
    exp = db.query(Experiment).filter(Experiment.id == experiment_id).first()
    if not exp:
        raise HTTPException(status_code=404, detail="Experiment not found")

    progress = _active_experiments.get(experiment_id, {})
    rounds_done = db.query(RoundMetric).filter(RoundMetric.experiment_id == experiment_id).count()

    return {
        "experiment_id": experiment_id,
        "status": exp.status,
        "rounds_completed": rounds_done,
        "total_rounds": exp.num_rounds,
        "progress_pct": int((rounds_done / exp.num_rounds) * 100) if exp.num_rounds > 0 else 0,
        "active": progress,
    }


@router.get("/experiments/{experiment_id}/rounds", response_model=List[RoundMetricResponse])
def get_rounds(experiment_id: int, db: Session = Depends(get_db)):
    return db.query(RoundMetric).filter(
        RoundMetric.experiment_id == experiment_id
    ).order_by(RoundMetric.round_number).all()


@router.delete("/experiments/{experiment_id}", response_model=StatusResponse)
def delete_experiment(experiment_id: int, db: Session = Depends(get_db)):
    exp = db.query(Experiment).filter(Experiment.id == experiment_id).first()
    if not exp:
        raise HTTPException(status_code=404, detail="Experiment not found")
    db.delete(exp)
    db.commit()
    return StatusResponse(status="success", message=f"Experiment {experiment_id} deleted")


@router.get("/stats/summary")
def get_stats_summary(db: Session = Depends(get_db)):
    """Get overall dashboard stats."""
    total = db.query(Experiment).count()
    completed = db.query(Experiment).filter(Experiment.status == "completed").count()
    running = db.query(Experiment).filter(Experiment.status == "running").count()
    failed = db.query(Experiment).filter(Experiment.status == "failed").count()

    results = db.query(FinalResult).all()
    avg_accuracy = sum(r.accuracy for r in results if r.accuracy) / max(1, len(results))
    best = max(results, key=lambda r: r.accuracy or 0, default=None)

    return {
        "total_experiments": total,
        "completed": completed,
        "running": running,
        "failed": failed,
        "avg_accuracy": round(avg_accuracy, 4),
        "best_accuracy": round(best.accuracy, 4) if best else None,
        "best_experiment_id": best.experiment_id if best else None,
    }
