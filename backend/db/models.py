from sqlalchemy import create_engine, Column, Integer, String, Float, JSON, DateTime, Boolean, ForeignKey, Text
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, relationship
from datetime import datetime
import os

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./federated_ml.db")

engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False} if "sqlite" in DATABASE_URL else {})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


class Experiment(Base):
    __tablename__ = "experiments"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)
    num_clients = Column(Integer, default=5)
    num_rounds = Column(Integer, default=10)
    data_split = Column(String(50), default="iid")  # iid or non_iid
    privacy_enabled = Column(Boolean, default=False)
    epsilon = Column(Float, nullable=True)  # DP budget
    delta = Column(Float, nullable=True)
    noise_multiplier = Column(Float, nullable=True)
    max_grad_norm = Column(Float, nullable=True)
    model_name = Column(String(255), default="distilbert-base-uncased")
    learning_rate = Column(Float, default=2e-5)
    batch_size = Column(Integer, default=32)
    local_epochs = Column(Integer, default=1)
    status = Column(String(50), default="pending")  # pending, running, completed, failed
    created_at = Column(DateTime, default=datetime.utcnow)
    completed_at = Column(DateTime, nullable=True)
    config = Column(JSON, nullable=True)

    rounds = relationship("RoundMetric", back_populates="experiment", cascade="all, delete-orphan")
    final_result = relationship("FinalResult", back_populates="experiment", uselist=False, cascade="all, delete-orphan")
    client_stats = relationship("ClientDataStat", back_populates="experiment", cascade="all, delete-orphan")


class RoundMetric(Base):
    __tablename__ = "round_metrics"

    id = Column(Integer, primary_key=True, index=True)
    experiment_id = Column(Integer, ForeignKey("experiments.id"), nullable=False)
    round_number = Column(Integer, nullable=False)
    global_loss = Column(Float, nullable=True)
    global_accuracy = Column(Float, nullable=True)
    global_f1 = Column(Float, nullable=True)
    client_losses = Column(JSON, nullable=True)   # {client_id: loss}
    client_accuracies = Column(JSON, nullable=True)
    aggregation_time = Column(Float, nullable=True)
    timestamp = Column(DateTime, default=datetime.utcnow)

    experiment = relationship("Experiment", back_populates="rounds")


class FinalResult(Base):
    __tablename__ = "final_results"

    id = Column(Integer, primary_key=True, index=True)
    experiment_id = Column(Integer, ForeignKey("experiments.id"), nullable=False)
    accuracy = Column(Float, nullable=True)
    f1_macro = Column(Float, nullable=True)
    f1_weighted = Column(Float, nullable=True)
    precision_macro = Column(Float, nullable=True)
    recall_macro = Column(Float, nullable=True)
    per_class_metrics = Column(JSON, nullable=True)
    confusion_matrix = Column(JSON, nullable=True)
    comparison_type = Column(String(100), nullable=True)  # federated, local, centralized, federated_dp
    total_training_time = Column(Float, nullable=True)
    timestamp = Column(DateTime, default=datetime.utcnow)

    experiment = relationship("Experiment", back_populates="final_result")


class ClientDataStat(Base):
    __tablename__ = "client_data_stats"

    id = Column(Integer, primary_key=True, index=True)
    experiment_id = Column(Integer, ForeignKey("experiments.id"), nullable=False)
    client_id = Column(Integer, nullable=False)
    class_distribution = Column(JSON, nullable=True)  # {class_name: count}
    total_samples = Column(Integer, nullable=True)
    split_type = Column(String(50), nullable=True)

    experiment = relationship("Experiment", back_populates="client_stats")


def init_db():
    Base.metadata.create_all(bind=engine)
