from pydantic import BaseModel, Field, validator
from typing import Optional, List, Dict, Any
from datetime import datetime


class ExperimentCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    description: Optional[str] = None
    num_clients: int = Field(default=5, ge=2, le=20)
    num_rounds: int = Field(default=10, ge=1, le=50)
    data_split: str = Field(default="iid")  # "iid" | "non_iid"
    privacy_enabled: bool = False
    epsilon: Optional[float] = Field(default=None, ge=0.1, le=100.0)
    delta: Optional[float] = Field(default=1e-5)
    noise_multiplier: Optional[float] = Field(default=1.1, ge=0.1)
    max_grad_norm: Optional[float] = Field(default=1.0, ge=0.1)
    model_name: str = Field(default="distilbert-base-uncased")
    learning_rate: float = Field(default=2e-5, ge=1e-6, le=1e-3)
    batch_size: int = Field(default=16, ge=4, le=128)
    local_epochs: int = Field(default=1, ge=1, le=5)
    max_train_samples: int = Field(default=5000, ge=500, le=50000)

    @validator("data_split")
    def validate_split(cls, v):
        if v not in ("iid", "non_iid"):
            raise ValueError("data_split must be 'iid' or 'non_iid'")
        return v


class ExperimentResponse(BaseModel):
    id: int
    name: str
    description: Optional[str]
    num_clients: int
    num_rounds: int
    data_split: str
    privacy_enabled: bool
    epsilon: Optional[float]
    noise_multiplier: Optional[float]
    model_name: str
    status: str
    created_at: datetime
    completed_at: Optional[datetime]

    class Config:
        from_attributes = True


class RoundMetricResponse(BaseModel):
    id: int
    experiment_id: int
    round_number: int
    global_loss: Optional[float]
    global_accuracy: Optional[float]
    global_f1: Optional[float]
    client_losses: Optional[Dict]
    client_accuracies: Optional[Dict]
    aggregation_time: Optional[float]
    timestamp: datetime

    class Config:
        from_attributes = True


class FinalResultResponse(BaseModel):
    id: int
    experiment_id: int
    accuracy: Optional[float]
    f1_macro: Optional[float]
    f1_weighted: Optional[float]
    precision_macro: Optional[float]
    recall_macro: Optional[float]
    per_class_metrics: Optional[Dict]
    confusion_matrix: Optional[List]
    comparison_type: Optional[str]
    total_training_time: Optional[float]
    timestamp: datetime

    class Config:
        from_attributes = True


class ClientDataStatResponse(BaseModel):
    id: int
    experiment_id: int
    client_id: int
    class_distribution: Optional[Dict]
    total_samples: Optional[int]
    split_type: Optional[str]

    class Config:
        from_attributes = True


class ExperimentDetailResponse(BaseModel):
    experiment: ExperimentResponse
    rounds: List[RoundMetricResponse]
    final_result: Optional[FinalResultResponse]
    client_stats: List[ClientDataStatResponse]


class PredictRequest(BaseModel):
    text: str = Field(..., min_length=10, max_length=1000)
    experiment_id: Optional[int] = None  # use model from specific experiment


class PredictResponse(BaseModel):
    text: str
    predicted_class: str
    confidence: float
    probabilities: Dict[str, float]


class ComparisonRequest(BaseModel):
    experiment_ids: List[int] = Field(..., min_items=2)


class StatusResponse(BaseModel):
    status: str
    message: str
    data: Optional[Dict] = None
