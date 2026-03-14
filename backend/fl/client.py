"""
Federated Learning Client.
Each client fine-tunes a local copy of the model on its own data shard.
Supports Differential Privacy via Opacus.
"""
import torch
import torch.nn as nn
from torch.utils.data import DataLoader, TensorDataset
from transformers import AutoTokenizer
from datasets import Dataset
from typing import Dict, Tuple, Optional, List
import numpy as np
import time
import logging
import copy

logger = logging.getLogger(__name__)

try:
    from opacus import PrivacyEngine
    from opacus.validators import ModuleValidator
    OPACUS_AVAILABLE = True
except ImportError:
    logger.warning("Opacus not available. DP training disabled.")
    OPACUS_AVAILABLE = False


MAX_LENGTH = 128


def tokenize_dataset(dataset: Dataset, tokenizer, max_length: int = MAX_LENGTH) -> TensorDataset:
    """Convert HuggingFace dataset to PyTorch TensorDataset."""
    texts = dataset["text"] if "text" in dataset.column_names else dataset["sentence"]
    labels = dataset["label"]

    encoding = tokenizer(
        list(texts),
        max_length=max_length,
        padding="max_length",
        truncation=True,
        return_tensors="pt",
    )

    label_tensor = torch.tensor(labels, dtype=torch.long)
    return TensorDataset(
        encoding["input_ids"],
        encoding["attention_mask"],
        label_tensor,
    )


class FLClient:
    """A single federated learning client (simulated hospital)."""

    def __init__(
        self,
        client_id: int,
        dataset: Dataset,
        model_name: str = "distilbert-base-uncased",
        learning_rate: float = 2e-5,
        batch_size: int = 16,
        local_epochs: int = 1,
        device: Optional[torch.device] = None,
        # DP params
        privacy_enabled: bool = False,
        noise_multiplier: float = 1.1,
        max_grad_norm: float = 1.0,
        delta: float = 1e-5,
    ):
        self.client_id = client_id
        self.dataset = dataset
        self.model_name = model_name
        self.lr = learning_rate
        self.batch_size = batch_size
        self.local_epochs = local_epochs
        self.device = device or (torch.device("cuda") if torch.cuda.is_available() else torch.device("cpu"))
        self.privacy_enabled = privacy_enabled and OPACUS_AVAILABLE
        self.noise_multiplier = noise_multiplier
        self.max_grad_norm = max_grad_norm
        self.delta = delta
        self.num_samples = len(dataset)

    def train(
        self,
        global_weights: Dict[str, torch.Tensor],
        tokenizer,
    ) -> Tuple[Dict[str, torch.Tensor], Dict]:
        """
        Local training step.
        Returns updated weights and training metrics.
        """
        from transformers import AutoModelForSequenceClassification

        # Load fresh model with global weights
        model = AutoModelForSequenceClassification.from_pretrained(
            self.model_name, num_labels=5, ignore_mismatched_sizes=True
        )
        model.load_state_dict(global_weights, strict=False)
        model.to(self.device)
        model.train()

        # Prepare data
        tensor_dataset = tokenize_dataset(self.dataset, tokenizer)
        loader = DataLoader(tensor_dataset, batch_size=self.batch_size, shuffle=True)

        optimizer = torch.optim.AdamW(model.parameters(), lr=self.lr, weight_decay=0.01)
        criterion = nn.CrossEntropyLoss()

        privacy_engine = None
        if self.privacy_enabled:
            try:
                model = ModuleValidator.fix(model)
                privacy_engine = PrivacyEngine()
                model, optimizer, loader = privacy_engine.make_private(
                    module=model,
                    optimizer=optimizer,
                    data_loader=loader,
                    noise_multiplier=self.noise_multiplier,
                    max_grad_norm=self.max_grad_norm,
                )
                logger.info(f"Client {self.client_id}: DP enabled (σ={self.noise_multiplier}, C={self.max_grad_norm})")
            except Exception as e:
                logger.warning(f"Client {self.client_id}: DP setup failed: {e}. Training without DP.")
                privacy_engine = None

        total_loss = 0.0
        correct = 0
        total = 0
        start_time = time.time()

        for epoch in range(self.local_epochs):
            for batch in loader:
                input_ids, attention_mask, labels = [b.to(self.device) for b in batch]
                optimizer.zero_grad()
                outputs = model(input_ids=input_ids, attention_mask=attention_mask)
                loss = criterion(outputs.logits, labels)
                loss.backward()
                optimizer.step()

                total_loss += loss.item()
                preds = outputs.logits.argmax(dim=-1)
                correct += (preds == labels).sum().item()
                total += labels.size(0)

        train_time = time.time() - start_time
        avg_loss = total_loss / max(1, (len(loader) * self.local_epochs))
        accuracy = correct / max(1, total)

        # Extract epsilon if DP
        epsilon_spent = None
        if privacy_engine:
            try:
                epsilon_spent = privacy_engine.get_epsilon(self.delta)
            except Exception:
                pass

        metrics = {
            "client_id": self.client_id,
            "loss": avg_loss,
            "accuracy": accuracy,
            "num_samples": self.num_samples,
            "train_time": train_time,
            "epsilon_spent": epsilon_spent,
            "dp_enabled": self.privacy_enabled and privacy_engine is not None,
        }

        # Get updated weights (unwrap DP model if needed)
        if privacy_engine and hasattr(model, "_module"):
            updated_weights = {k: v.clone().cpu() for k, v in model._module.state_dict().items()}
        else:
            updated_weights = {k: v.clone().cpu() for k, v in model.state_dict().items()}

        logger.info(
            f"Client {self.client_id}: loss={avg_loss:.4f}, acc={accuracy:.4f}, "
            f"time={train_time:.1f}s, dp={metrics['dp_enabled']}"
        )
        return updated_weights, metrics
