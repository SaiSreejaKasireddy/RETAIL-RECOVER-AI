import csv
import json
from pathlib import Path
from typing import Any

import joblib
from sklearn.metrics import (
    accuracy_score,
    precision_recall_fscore_support,
)
from sklearn.model_selection import train_test_split

from app.ml.category_classifier import (
    MODEL_NAME,
    MODEL_VERSION,
    build_category_pipeline,
)
from app.ml.category_taxonomy import CATEGORY_LABELS

BACKEND_DIR = Path(__file__).resolve().parents[2]
PROJECT_ROOT = BACKEND_DIR.parent
DATASET_PATH = (
    PROJECT_ROOT / "ml_training" / "data" / "complaint_categories_synthetic.csv"
)
ARTIFACT_DIR = Path(__file__).resolve().parent / "artifacts"
ARTIFACT_PATH = ARTIFACT_DIR / "category_classifier.joblib"
METRICS_PATH = ARTIFACT_DIR / "category_classifier_evaluation.json"
TEST_SIZE = 0.2
RANDOM_STATE = 42


def _read_dataset(dataset_path: Path) -> tuple[list[str], list[str]]:
    texts: list[str] = []
    labels: list[str] = []
    with dataset_path.open(encoding="utf-8", newline="") as dataset_file:
        for row in csv.DictReader(dataset_file):
            text = row["text"].strip()
            label = row["category"].strip()
            if not text or not label:
                raise ValueError("Dataset rows must contain text and category.")
            texts.append(text)
            labels.append(label)

    if not texts:
        raise ValueError("Training dataset is empty.")
    unexpected_labels = set(labels) - set(CATEGORY_LABELS)
    missing_labels = set(CATEGORY_LABELS) - set(labels)
    if unexpected_labels or missing_labels:
        raise ValueError(
            f"Dataset category mismatch; unexpected={sorted(unexpected_labels)}, "
            f"missing={sorted(missing_labels)}."
        )
    if min(labels.count(category) for category in CATEGORY_LABELS) < 2:
        raise ValueError("Each category needs at least two rows for a stratified split.")
    return texts, labels


def train_category_classifier(
    dataset_path: Path = DATASET_PATH,
    artifact_dir: Path = ARTIFACT_DIR,
) -> dict[str, Any]:
    texts, labels = _read_dataset(dataset_path)
    train_texts, test_texts, train_labels, test_labels = train_test_split(
        texts,
        labels,
        test_size=TEST_SIZE,
        random_state=RANDOM_STATE,
        stratify=labels,
    )

    pipeline = build_category_pipeline()
    pipeline.fit(train_texts, train_labels)
    predictions = pipeline.predict(test_texts)
    precision, recall, f1, _ = precision_recall_fscore_support(
        test_labels,
        predictions,
        labels=list(CATEGORY_LABELS),
        average="macro",
        zero_division=0,
    )
    metrics: dict[str, Any] = {
        "evaluation_scope": "synthetic demonstration data only",
        "dataset_size": len(texts),
        "train_size": len(train_texts),
        "test_size": len(test_texts),
        "test_size_fraction": TEST_SIZE,
        "random_state": RANDOM_STATE,
        "categories": list(CATEGORY_LABELS),
        "accuracy": float(accuracy_score(test_labels, predictions)),
        "precision_macro": float(precision),
        "recall_macro": float(recall),
        "f1_macro": float(f1),
    }

    artifact_dir.mkdir(parents=True, exist_ok=True)
    artifact = {
        "model_name": MODEL_NAME,
        "model_version": MODEL_VERSION,
        "categories": list(CATEGORY_LABELS),
        "pipeline": pipeline,
    }
    joblib.dump(artifact, artifact_dir / ARTIFACT_PATH.name)
    (artifact_dir / METRICS_PATH.name).write_text(
        json.dumps(metrics, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    return metrics


if __name__ == "__main__":
    print(json.dumps(train_category_classifier(), indent=2, sort_keys=True))
