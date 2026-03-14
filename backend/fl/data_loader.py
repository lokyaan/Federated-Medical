"""
Data loader and splitter for PubMed 20k RCT dataset.

Handles IID and Non-IID splits across simulated federated clients (hospitals).

Dataset: PubMed 20k RCT (HuggingFace)

Format:
{text: str, label: str}

Labels:
BACKGROUND
OBJECTIVE
METHODS
RESULTS
CONCLUSIONS
"""

import numpy as np
from typing import List, Dict, Tuple, Optional
from datasets import load_dataset, Dataset
from collections import defaultdict
import logging

logger = logging.getLogger(__name__)

# -------------------------------------------------------
# LABELS
# -------------------------------------------------------

LABEL_MAP = {
    "BACKGROUND": 0,
    "OBJECTIVE": 1,
    "METHODS": 2,
    "RESULTS": 3,
    "CONCLUSIONS": 4,
}

ID2LABEL = {v: k for k, v in LABEL_MAP.items()}

NUM_CLASSES = 5
CLASS_NAMES = list(LABEL_MAP.keys())


# -------------------------------------------------------
# DATASET SOURCES
# -------------------------------------------------------

_DATASET_LOADERS = [
    ("armanc/pubmed-rct20k", None, "text", "label"),
    ("pietrolesci/pubmed-20k-rct", None, "text", "label"),
    ("pubmed-rct", "20k", "text", "label"),
]


# -------------------------------------------------------
# LABEL NORMALIZATION
# -------------------------------------------------------

def _normalize_label(raw) -> Optional[int]:

    if isinstance(raw, int):
        return raw if 0 <= raw < NUM_CLASSES else None

    s = str(raw).strip().upper()

    if s in LABEL_MAP:
        return LABEL_MAP[s]

    for key in LABEL_MAP:
        if key.startswith(s[:4]) or s.startswith(key[:4]):
            return LABEL_MAP[key]

    try:
        v = int(s)
        return v if 0 <= v < NUM_CLASSES else None
    except ValueError:
        return None


# -------------------------------------------------------
# SAFE DATASET LOADER
# -------------------------------------------------------

def _try_load(repo, config, text_col, label_col, split) -> Optional[Dataset]:

    try:
        if config:
            ds = load_dataset(repo, config, split=split)
        else:
            ds = load_dataset(repo, split=split)

    except TypeError:

        try:
            if config:
                ds = load_dataset(repo, config, split=split, trust_remote_code=True)
            else:
                ds = load_dataset(repo, split=split, trust_remote_code=True)

        except Exception as e:
            logger.warning(f"{repo} failed: {e}")
            return None

    except Exception as e:
        logger.warning(f"{repo} failed: {e}")
        return None

    if text_col not in ds.column_names or label_col not in ds.column_names:
        logger.warning(f"{repo} missing required columns")
        return None

    def normalise(ex):

        lid = _normalize_label(ex[label_col])

        return {
            "text": str(ex[text_col]),
            "label": lid if lid is not None else -1
        }

    ds = ds.map(normalise, remove_columns=ds.column_names)

    ds = ds.filter(lambda x: x["label"] != -1)

    if len(ds) == 0:
        return None

    logger.info(f"Loaded {len(ds)} samples from {repo} ({split})")

    return ds


# -------------------------------------------------------
# STRATIFIED SAMPLING
# -------------------------------------------------------

def _stratified_sample(ds: Dataset, n: int) -> Dataset:

    labels = np.array(ds["label"])

    selected = []

    per_class = n // NUM_CLASSES

    for cls_id in range(NUM_CLASSES):

        cls_idx = np.where(labels == cls_id)[0]

        k = min(per_class, len(cls_idx))

        chosen = np.random.choice(cls_idx, k, replace=False)

        selected.extend(chosen.tolist())

    np.random.shuffle(selected)

    return ds.select(selected)


# -------------------------------------------------------
# LOG DISTRIBUTION
# -------------------------------------------------------

def _log_distribution(ds: Dataset, tag: str = ""):

    dist = defaultdict(int)

    for l in ds["label"]:
        dist[ID2LABEL.get(l, str(l))] += 1

    logger.info(
        f"Distribution [{tag}] : "
        + " | ".join(f"{k}:{v}" for k, v in sorted(dist.items()))
    )


# -------------------------------------------------------
# OFFLINE FALLBACK
# -------------------------------------------------------

def _offline_fallback(num_samples: int, split: str) -> Dataset:

    logger.warning("Using synthetic offline fallback dataset")

    np.random.seed(42 if split == "train" else 99)

    texts = []
    labels = []

    sample_sentences = {
        "BACKGROUND": "Cardiovascular disease remains a leading cause of mortality worldwide.",
        "OBJECTIVE": "The objective of this study was to evaluate treatment efficacy.",
        "METHODS": "We conducted a randomized controlled trial across multiple hospitals.",
        "RESULTS": "The treatment group showed significant improvement over placebo.",
        "CONCLUSIONS": "These findings support the clinical use of the treatment.",
    }

    per_class = num_samples // NUM_CLASSES

    for label_name, label_id in LABEL_MAP.items():

        for _ in range(per_class):

            texts.append(sample_sentences[label_name])

            labels.append(label_id)

    idx = np.random.permutation(len(texts))

    return Dataset.from_dict({
        "text": [texts[i] for i in idx],
        "label": [labels[i] for i in idx]
    })


# -------------------------------------------------------
# MAIN DATA LOADER
# -------------------------------------------------------

def load_pubmed_20k(max_samples: Optional[int] = None, split: str = "train") -> Dataset:

    split_map = {
        "validation": ["validation", "dev"],
        "train": ["train"],
        "test": ["test"]
    }

    possible_splits = split_map.get(split, [split])

    for repo, config, text_col, label_col in _DATASET_LOADERS:

        for s in possible_splits:

            ds = _try_load(repo, config, text_col, label_col, s)

            if ds is not None:

                if max_samples and len(ds) > max_samples:
                    ds = _stratified_sample(ds, max_samples)

                _log_distribution(ds, f"{repo}-{s}")

                return ds

    logger.warning("All HuggingFace sources failed. Using fallback.")

    return _offline_fallback(max_samples or 5000, split)


# -------------------------------------------------------
# IID SPLIT
# -------------------------------------------------------

def split_iid(dataset: Dataset, num_clients: int, seed: int = 42) -> List[Dataset]:

    np.random.seed(seed)

    indices = np.random.permutation(len(dataset))

    client_indices = np.array_split(indices, num_clients)

    return [dataset.select(idx.tolist()) for idx in client_indices]


# -------------------------------------------------------
# NON IID SPLIT
# -------------------------------------------------------

def split_non_iid(dataset: Dataset, num_clients: int, alpha: float = 0.5, seed: int = 42) -> List[Dataset]:

    np.random.seed(seed)

    labels = np.array(dataset["label"])

    client_indices = [[] for _ in range(num_clients)]

    for class_id in range(NUM_CLASSES):

        class_idx = np.where(labels == class_id)[0]

        np.random.shuffle(class_idx)

        proportions = np.random.dirichlet([alpha] * num_clients)

        proportions = (proportions * len(class_idx)).astype(int)

        proportions[-1] = len(class_idx) - proportions[:-1].sum()

        split_pts = np.cumsum(proportions)[:-1]

        splits = np.split(class_idx, split_pts)

        for c, s in enumerate(splits):
            client_indices[c].extend(s.tolist())

    return [dataset.select(sorted(idx)) for idx in client_indices]


# -------------------------------------------------------
# CLIENT DATA STATS
# -------------------------------------------------------

def get_client_data_stats(client_datasets: List[Dataset]) -> List[Dict]:

    stats = []

    for cid, ds in enumerate(client_datasets):

        dist = defaultdict(int)

        for lbl in ds["label"]:
            dist[ID2LABEL[lbl]] += 1

        stats.append({
            "client_id": cid,
            "total_samples": len(ds),
            "class_distribution": dict(dist)
        })

    return stats


# -------------------------------------------------------
# MAIN FEDERATED DATA PREP
# -------------------------------------------------------

def prepare_client_splits(
        num_clients: int,
        split_type: str = "iid",
        alpha: float = 0.5,
        max_train_samples: int = 5000,
        max_val_samples: int = 1000,
        seed: int = 42
) -> Tuple[List[Dataset], Dataset, Dict]:

    np.random.seed(seed)

    train_data = load_pubmed_20k(max_samples=max_train_samples, split="train")

    val_data = load_pubmed_20k(max_samples=max_val_samples, split="validation")

    if split_type == "iid":
        client_datasets = split_iid(train_data, num_clients, seed)
    else:
        client_datasets = split_non_iid(train_data, num_clients, alpha=alpha, seed=seed)

    stats = get_client_data_stats(client_datasets)

    logger.info(
        f"Ready: {num_clients} clients | split={split_type} "
        f"| train={len(train_data)} | val={len(val_data)}"
    )

    return client_datasets, val_data, stats