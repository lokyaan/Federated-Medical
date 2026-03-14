"""
BERT/DistilBERT model wrapper for PubMed RCT sentence classification.
"""
import torch
import torch.nn as nn
from transformers import (
    AutoTokenizer,
    AutoModelForSequenceClassification,
    DistilBertForSequenceClassification,
)
from typing import Optional, Dict, Any
import logging

logger = logging.getLogger(__name__)

SUPPORTED_MODELS = {
    "distilbert-base-uncased": "distilbert-base-uncased",
    "bert-base-uncased": "bert-base-uncased",
    "microsoft/BiomedNLP-PubMedBERT-base-uncased-abstract": "microsoft/BiomedNLP-PubMedBERT-base-uncased-abstract",
}

NUM_LABELS = 5
LABEL_NAMES = ["BACKGROUND", "OBJECTIVE", "METHODS", "RESULTS", "CONCLUSIONS"]


def get_model_and_tokenizer(model_name: str = "distilbert-base-uncased"):
    """Load pretrained model and tokenizer."""
    actual_name = SUPPORTED_MODELS.get(model_name, "distilbert-base-uncased")
    logger.info(f"Loading model: {actual_name}")

    tokenizer = AutoTokenizer.from_pretrained(actual_name)
    model = AutoModelForSequenceClassification.from_pretrained(
        actual_name,
        num_labels=NUM_LABELS,
        id2label={i: l for i, l in enumerate(LABEL_NAMES)},
        label2id={l: i for i, l in enumerate(LABEL_NAMES)},
    )
    return model, tokenizer


def get_device():
    if torch.cuda.is_available():
        return torch.device("cuda")
    elif torch.backends.mps.is_available():
        return torch.device("mps")
    return torch.device("cpu")


class ModelWrapper:
    """Wraps HuggingFace model for federated training."""

    def __init__(self, model_name: str = "distilbert-base-uncased"):
        self.model_name = model_name
        self.device = get_device()
        self.model, self.tokenizer = get_model_and_tokenizer(model_name)
        self.model.to(self.device)

    def get_weights(self) -> Dict[str, torch.Tensor]:
        """Extract model weights (for FL aggregation)."""
        return {k: v.clone().cpu() for k, v in self.model.state_dict().items()}

    def set_weights(self, weights: Dict[str, torch.Tensor]):
        """Load weights into model (after FL aggregation)."""
        self.model.load_state_dict({k: v.to(self.device) for k, v in weights.items()})

    def save(self, path: str):
        self.model.save_pretrained(path)
        self.tokenizer.save_pretrained(path)

    def load(self, path: str):
        self.model = AutoModelForSequenceClassification.from_pretrained(path)
        self.model.to(self.device)


def fedavg(client_weights: list, client_sizes: list) -> Dict[str, torch.Tensor]:
    """
    Federated Averaging: weighted average of client model weights.
    Weights proportional to dataset size.
    """
    total = sum(client_sizes)
    avg_weights = {}

    for key in client_weights[0].keys():
        weighted = torch.stack([
            client_weights[i][key].float() * (client_sizes[i] / total)
            for i in range(len(client_weights))
        ])
        avg_weights[key] = weighted.sum(dim=0)

    return avg_weights
