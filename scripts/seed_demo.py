#!/usr/bin/env python3
"""
Seed script: Populates the DB with demo experiments + synthetic results
so you can explore the frontend immediately without waiting for real training.
Run: python scripts/seed_demo.py
"""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'backend'))

import random
import json
import math
from datetime import datetime, timedelta

os.environ.setdefault("DATABASE_URL", "sqlite:///./backend/federated_ml.db")

from db.models import init_db, SessionLocal
from db.models import Experiment, RoundMetric, FinalResult, ClientDataStat

random.seed(42)

EXPERIMENTS = [
    {
        "name": "FL-5clients-IID-NoDp",
        "description": "Baseline federated learning, 5 hospitals, IID data",
        "num_clients": 5, "num_rounds": 10, "data_split": "iid",
        "privacy_enabled": False, "model_name": "distilbert-base-uncased",
        "learning_rate": 2e-5, "batch_size": 16, "local_epochs": 1,
        "comparison_type": "federated",
        "final_acc": 0.84, "final_f1": 0.83,
    },
    {
        "name": "FL-5clients-NonIID-NoDp",
        "description": "Non-IID split simulating specialized hospitals",
        "num_clients": 5, "num_rounds": 10, "data_split": "non_iid",
        "privacy_enabled": False, "model_name": "distilbert-base-uncased",
        "learning_rate": 2e-5, "batch_size": 16, "local_epochs": 1,
        "comparison_type": "federated",
        "final_acc": 0.76, "final_f1": 0.74,
    },
    {
        "name": "FL-5clients-IID-DP-eps10",
        "description": "FL with mild differential privacy (ε=10)",
        "num_clients": 5, "num_rounds": 10, "data_split": "iid",
        "privacy_enabled": True, "epsilon": 10.0, "noise_multiplier": 0.8,
        "max_grad_norm": 1.0, "model_name": "distilbert-base-uncased",
        "learning_rate": 2e-5, "batch_size": 16, "local_epochs": 1,
        "comparison_type": "federated_dp",
        "final_acc": 0.81, "final_f1": 0.80,
    },
    {
        "name": "FL-5clients-IID-DP-eps1",
        "description": "FL with strong differential privacy (ε=1)",
        "num_clients": 5, "num_rounds": 10, "data_split": "iid",
        "privacy_enabled": True, "epsilon": 1.0, "noise_multiplier": 1.5,
        "max_grad_norm": 1.0, "model_name": "distilbert-base-uncased",
        "learning_rate": 2e-5, "batch_size": 16, "local_epochs": 1,
        "comparison_type": "federated_dp",
        "final_acc": 0.71, "final_f1": 0.69,
    },
    {
        "name": "FL-10clients-NonIID-DP-eps5",
        "description": "10 hospitals, non-IID data, moderate DP (ε=5)",
        "num_clients": 10, "num_rounds": 15, "data_split": "non_iid",
        "privacy_enabled": True, "epsilon": 5.0, "noise_multiplier": 1.1,
        "max_grad_norm": 1.0, "model_name": "distilbert-base-uncased",
        "learning_rate": 2e-5, "batch_size": 16, "local_epochs": 1,
        "comparison_type": "federated_dp",
        "final_acc": 0.73, "final_f1": 0.71,
    },
]

CLASS_NAMES = ["BACKGROUND", "OBJECTIVE", "METHODS", "RESULTS", "CONCLUSIONS"]


def make_round_metrics(num_rounds, num_clients, final_acc, privacy=False):
    """Generate realistic-looking training curves."""
    rounds = []
    noise_scale = 0.03 if not privacy else 0.06

    for r in range(num_rounds):
        progress = (r + 1) / num_rounds
        # Smooth convergence with noise
        base_loss = 1.6 * math.exp(-2.5 * progress) + 0.25 + random.gauss(0, noise_scale)
        base_acc = final_acc * (1 - math.exp(-3 * progress)) + random.gauss(0, noise_scale / 2)
        base_f1 = base_acc * 0.98

        client_losses = {}
        client_accs = {}
        for c in range(num_clients):
            client_noise = random.gauss(0, 0.04)
            client_losses[str(c)] = max(0.1, base_loss + client_noise)
            client_accs[str(c)] = min(1.0, max(0.0, base_acc + client_noise * 0.5))

        rounds.append({
            "round_number": r + 1,
            "global_loss": round(max(0.1, base_loss), 4),
            "global_accuracy": round(min(1.0, max(0.0, base_acc)), 4),
            "global_f1": round(min(1.0, max(0.0, base_f1)), 4),
            "client_losses": client_losses,
            "client_accuracies": client_accs,
            "aggregation_time": round(random.uniform(30, 90), 1),
        })
    return rounds


def make_final_result(final_acc, final_f1, comparison_type, total_rounds):
    f1w = final_f1 * 1.01
    precision = final_f1 * 1.02
    recall = final_f1 * 0.99

    per_class = {}
    for cls in CLASS_NAMES:
        base = final_f1 + random.gauss(0, 0.05)
        per_class[cls] = {
            "precision": round(min(1.0, max(0.0, base + 0.02)), 3),
            "recall": round(min(1.0, max(0.0, base - 0.01)), 3),
            "f1-score": round(min(1.0, max(0.0, base)), 3),
            "support": random.randint(150, 400),
        }
    per_class["macro avg"] = {
        "precision": round(precision, 3),
        "recall": round(recall, 3),
        "f1-score": round(final_f1, 3),
    }
    per_class["weighted avg"] = {
        "precision": round(precision * 1.01, 3),
        "recall": round(recall * 1.01, 3),
        "f1-score": round(f1w, 3),
    }

    # Confusion matrix (5x5)
    n = 5
    cm = []
    for i in range(n):
        row = []
        for j in range(n):
            if i == j:
                row.append(random.randint(100, 200))
            else:
                row.append(random.randint(0, 30))
        cm.append(row)

    return {
        "accuracy": round(final_acc, 4),
        "f1_macro": round(final_f1, 4),
        "f1_weighted": round(f1w, 4),
        "precision_macro": round(precision, 4),
        "recall_macro": round(recall, 4),
        "per_class_metrics": per_class,
        "confusion_matrix": cm,
        "comparison_type": comparison_type,
        "total_training_time": round(total_rounds * random.uniform(45, 90), 1),
    }


def make_client_stats(num_clients, split_type):
    stats = []
    for c in range(num_clients):
        if split_type == "iid":
            dist = {cls: random.randint(180, 220) for cls in CLASS_NAMES}
        else:
            # Non-IID: each client specializes
            primary = CLASS_NAMES[c % len(CLASS_NAMES)]
            dist = {}
            for cls in CLASS_NAMES:
                dist[cls] = random.randint(200, 400) if cls == primary else random.randint(10, 60)
        stats.append({
            "client_id": c,
            "class_distribution": dist,
            "total_samples": sum(dist.values()),
            "split_type": split_type,
        })
    return stats


def seed():
    print("Initializing database...")
    init_db()
    db = SessionLocal()

    print(f"Seeding {len(EXPERIMENTS)} demo experiments...")
    created_at = datetime.utcnow() - timedelta(hours=len(EXPERIMENTS))

    for i, exp_data in enumerate(EXPERIMENTS):
        created = created_at + timedelta(hours=i)
        completed = created + timedelta(minutes=exp_data["num_rounds"] * 2)

        exp = Experiment(
            name=exp_data["name"],
            description=exp_data.get("description"),
            num_clients=exp_data["num_clients"],
            num_rounds=exp_data["num_rounds"],
            data_split=exp_data["data_split"],
            privacy_enabled=exp_data["privacy_enabled"],
            epsilon=exp_data.get("epsilon"),
            noise_multiplier=exp_data.get("noise_multiplier"),
            max_grad_norm=exp_data.get("max_grad_norm"),
            model_name=exp_data["model_name"],
            learning_rate=exp_data["learning_rate"],
            batch_size=exp_data["batch_size"],
            local_epochs=exp_data["local_epochs"],
            status="completed",
            created_at=created,
            completed_at=completed,
        )
        db.add(exp)
        db.flush()

        # Round metrics
        rounds = make_round_metrics(
            exp_data["num_rounds"], exp_data["num_clients"],
            exp_data["final_acc"], exp_data["privacy_enabled"]
        )
        for r in rounds:
            rm = RoundMetric(experiment_id=exp.id, **r)
            db.add(rm)

        # Final result
        fr_data = make_final_result(
            exp_data["final_acc"], exp_data["final_f1"],
            exp_data["comparison_type"], exp_data["num_rounds"]
        )
        fr = FinalResult(experiment_id=exp.id, **fr_data)
        db.add(fr)

        # Client stats
        for stat in make_client_stats(exp_data["num_clients"], exp_data["data_split"]):
            cds = ClientDataStat(experiment_id=exp.id, **stat)
            db.add(cds)

        print(f"  ✓ {exp_data['name']} (acc={exp_data['final_acc']:.2%})")

    db.commit()
    db.close()
    print("\n✅ Demo data seeded successfully!")
    print("   Start the backend: uvicorn main:app --reload --port 8000")
    print("   Start the frontend: npm run dev")


if __name__ == "__main__":
    seed()
