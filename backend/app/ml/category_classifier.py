from functools import lru_cache
from pathlib import Path
from typing import TypedDict

import joblib
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline

from app.ml.category_taxonomy import CATEGORY_LABELS, ComplaintCategory
from app.schemas.category_prediction import CategoryPrediction

MODEL_NAME = "tfidf_logistic_regression_complaint_category"
MODEL_VERSION = "0.1.0"
MODEL_ARTIFACT_PATH = Path(__file__).resolve().parent / "artifacts" / "category_classifier.joblib"


class CategoryModelArtifact(TypedDict):
    model_name: str
    model_version: str
    categories: list[str]
    pipeline: Pipeline


def build_category_pipeline() -> Pipeline:
    return Pipeline(
        steps=[
            (
                "tfidf",
                TfidfVectorizer(
                    lowercase=True,
                    strip_accents="unicode",
                    ngram_range=(1, 2),
                    sublinear_tf=True,
                ),
            ),
            (
                "classifier",
                LogisticRegression(max_iter=2000, random_state=42),
            ),
        ]
    )


@lru_cache(maxsize=1)
def load_category_model() -> CategoryModelArtifact:
    if not MODEL_ARTIFACT_PATH.is_file():
        raise FileNotFoundError(
            f"Category model artifact not found at {MODEL_ARTIFACT_PATH}. "
            "Run the category training module to create it."
        )

    artifact = joblib.load(MODEL_ARTIFACT_PATH)
    if not isinstance(artifact, dict) or not {
        "model_name",
        "model_version",
        "categories",
        "pipeline",
    }.issubset(artifact):
        raise ValueError("Category model artifact has an invalid structure.")
    if tuple(artifact["categories"]) != CATEGORY_LABELS:
        raise ValueError("Category model artifact uses an incompatible taxonomy.")

    pipeline = artifact["pipeline"]
    model_classes = tuple(
        pipeline.named_steps["classifier"].classes_.tolist()
    )
    if set(model_classes) != set(CATEGORY_LABELS):
        raise ValueError("Category model artifact is missing one or more categories.")
    return artifact


def predict_category(text: str) -> CategoryPrediction:
    if not text.strip():
        raise ValueError("Complaint text must not be empty.")

    artifact = load_category_model()
    pipeline = artifact["pipeline"]
    scores = pipeline.predict_proba([text])[0]
    classes = pipeline.named_steps["classifier"].classes_
    probabilities = {
        ComplaintCategory(label): float(score)
        for label, score in zip(classes, scores, strict=True)
    }
    category = max(probabilities, key=probabilities.__getitem__)

    return CategoryPrediction(
        category=category,
        probabilities=probabilities,
        top_probability=probabilities[category],
        model_name=artifact["model_name"],
        model_version=artifact["model_version"],
    )
