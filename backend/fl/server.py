"""
Federated Learning Server.
Orchestrates rounds: distributes global model → clients train → aggregates via FedAvg.
"""
import torch
import numpy as np
from typing import List, Dict, Optional, Callable, Any
from datasets import Dataset
import time
import logging
import copy

import sys, os as _os
sys.path.insert(0, _os.path.join(_os.path.dirname(__file__), '..'))
from fl.client import FLClient
from fl.data_loader import prepare_client_splits, CLASS_NAMES
from models.bert_classifier import fedavg

logger = logging.getLogger(__name__)


class FLServer:
    """Central FL server implementing FedAvg."""

    def __init__(
        self,
        model_name: str = "distilbert-base-uncased",
        num_clients: int = 5,
        num_rounds: int = 10,
        split_type: str = "iid",
        alpha: float = 0.5,
        learning_rate: float = 2e-5,
        batch_size: int = 16,
        local_epochs: int = 1,
        privacy_enabled: bool = False,
        noise_multiplier: float = 1.1,
        max_grad_norm: float = 1.0,
        epsilon: Optional[float] = None,
        delta: float = 1e-5,
        max_train_samples: int = 5000,
        max_val_samples: int = 1000,
        seed: int = 42,
    ):
        self.model_name = model_name
        self.num_clients = num_clients
        self.num_rounds = num_rounds
        self.split_type = split_type
        self.privacy_enabled = privacy_enabled
        self.noise_multiplier = noise_multiplier
        self.max_grad_norm = max_grad_norm
        self.epsilon = epsilon
        self.delta = delta

        # Load tokenizer
        from transformers import AutoTokenizer
        logger.info(f"Loading tokenizer: {model_name}")
        self.tokenizer = AutoTokenizer.from_pretrained(model_name)

        # Load and split data
        logger.info("Preparing data splits...")
        self.client_datasets, self.val_dataset, self.data_stats = prepare_client_splits(
            num_clients=num_clients,
            split_type=split_type,
            alpha=alpha,
            max_train_samples=max_train_samples,
            max_val_samples=max_val_samples,
            seed=seed,
        )

        # Initialize global model
        from transformers import AutoModelForSequenceClassification
        logger.info(f"Initializing global model: {model_name}")
        self.global_model = AutoModelForSequenceClassification.from_pretrained(
            model_name, num_labels=5, ignore_mismatched_sizes=True
        )
        self.global_weights = {k: v.clone().cpu() for k, v in self.global_model.state_dict().items()}

        # Build clients
        self.clients = [
            FLClient(
                client_id=i,
                dataset=self.client_datasets[i],
                model_name=model_name,
                learning_rate=learning_rate,
                batch_size=batch_size,
                local_epochs=local_epochs,
                privacy_enabled=privacy_enabled,
                noise_multiplier=noise_multiplier,
                max_grad_norm=max_grad_norm,
                delta=delta,
            )
            for i in range(num_clients)
        ]

        self.round_history: List[Dict] = []
        logger.info(f"FL Server ready: {num_clients} clients, {num_rounds} rounds, DP={privacy_enabled}")

    def evaluate_global_model(self) -> Dict:
        """Evaluate global model on validation set."""
        from transformers import AutoModelForSequenceClassification
        from torch.utils.data import DataLoader
        from .client import tokenize_dataset
        from sklearn.metrics import accuracy_score, f1_score, classification_report, confusion_matrix
        import torch.nn as nn

        device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        model = AutoModelForSequenceClassification.from_pretrained(
            self.model_name, num_labels=5, ignore_mismatched_sizes=True
        )
        model.load_state_dict(self.global_weights, strict=False)
        model.to(device)
        model.eval()

        tensor_ds = tokenize_dataset(self.val_dataset, self.tokenizer)
        loader = DataLoader(tensor_ds, batch_size=32, shuffle=False)
        criterion = nn.CrossEntropyLoss()

        all_preds, all_labels = [], []
        total_loss = 0.0

        with torch.no_grad():
            for batch in loader:
                input_ids, attention_mask, labels = [b.to(device) for b in batch]
                outputs = model(input_ids=input_ids, attention_mask=attention_mask)
                loss = criterion(outputs.logits, labels)
                total_loss += loss.item()
                preds = outputs.logits.argmax(dim=-1).cpu().numpy()
                all_preds.extend(preds)
                all_labels.extend(labels.cpu().numpy())

        avg_loss = total_loss / len(loader)
        accuracy = accuracy_score(all_labels, all_preds)
        f1_macro = f1_score(all_labels, all_preds, average="macro", zero_division=0)
        f1_weighted = f1_score(all_labels, all_preds, average="weighted", zero_division=0)

        report = classification_report(
            all_labels, all_preds,
            target_names=CLASS_NAMES,
            output_dict=True,
            zero_division=0
        )
        cm = confusion_matrix(all_labels, all_preds).tolist()

        return {
            "loss": avg_loss,
            "accuracy": accuracy,
            "f1_macro": f1_macro,
            "f1_weighted": f1_weighted,
            "per_class": report,
            "confusion_matrix": cm,
        }

    def run_round(self, round_num: int, progress_callback: Optional[Callable] = None) -> Dict:
        """Execute one FL round."""
        logger.info(f"\n{'='*50}")
        logger.info(f"ROUND {round_num + 1}/{self.num_rounds}")
        logger.info(f"{'='*50}")

        round_start = time.time()
        client_weights_list = []
        client_sizes = []
        client_metrics = []

        for i, client in enumerate(self.clients):
            logger.info(f"Training client {i + 1}/{self.num_clients}...")
            if progress_callback:
                progress_callback({
                    "type": "client_training",
                    "round": round_num + 1,
                    "client": i + 1,
                    "total_clients": self.num_clients
                })

            updated_weights, metrics = client.train(
                global_weights=copy.deepcopy(self.global_weights),
                tokenizer=self.tokenizer,
            )
            client_weights_list.append(updated_weights)
            client_sizes.append(client.num_samples)
            client_metrics.append(metrics)

        # FedAvg aggregation
        logger.info("Aggregating weights via FedAvg...")
        self.global_weights = fedavg(client_weights_list, client_sizes)

        # Evaluate global model
        eval_metrics = self.evaluate_global_model()

        round_time = time.time() - round_start
        round_result = {
            "round": round_num + 1,
            "global_loss": eval_metrics["loss"],
            "global_accuracy": eval_metrics["accuracy"],
            "global_f1": eval_metrics["f1_macro"],
            "client_losses": {m["client_id"]: m["loss"] for m in client_metrics},
            "client_accuracies": {m["client_id"]: m["accuracy"] for m in client_metrics},
            "aggregation_time": round_time,
            "client_metrics": client_metrics,
            "eval_metrics": eval_metrics,
        }

        self.round_history.append(round_result)
        logger.info(
            f"Round {round_num + 1} complete: "
            f"loss={eval_metrics['loss']:.4f}, "
            f"acc={eval_metrics['accuracy']:.4f}, "
            f"f1={eval_metrics['f1_macro']:.4f}"
        )
        return round_result

    def run(self, progress_callback: Optional[Callable] = None) -> Dict:
        """Run all FL rounds."""
        total_start = time.time()

        for r in range(self.num_rounds):
            round_result = self.run_round(r, progress_callback)
            if progress_callback:
                progress_callback({
                    "type": "round_complete",
                    "round": r + 1,
                    "metrics": round_result,
                })

        # Final evaluation
        final_eval = self.evaluate_global_model()
        total_time = time.time() - total_start

        summary = {
            "rounds": self.round_history,
            "final": final_eval,
            "total_time": total_time,
            "data_stats": self.data_stats,
            "config": {
                "num_clients": self.num_clients,
                "num_rounds": self.num_rounds,
                "split_type": self.split_type,
                "privacy_enabled": self.privacy_enabled,
                "model_name": self.model_name,
            }
        }

        if progress_callback:
            progress_callback({"type": "training_complete", "summary": summary})

        return summary
