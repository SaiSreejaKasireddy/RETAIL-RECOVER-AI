from collections.abc import Iterator
import math

import pytest
from sklearn.pipeline import Pipeline

from app.ml import category_classifier
from app.ml.category_classifier import load_category_model, predict_category
from app.ml.category_taxonomy import CATEGORY_LABELS, ComplaintCategory
from app.ml.train_category_classifier import DATASET_PATH, train_category_classifier


@pytest.fixture(scope="module", autouse=True)
def trained_model(tmp_path_factory) -> Iterator[None]:
    artifact_dir = tmp_path_factory.mktemp("category_model")
    original_artifact_path = category_classifier.MODEL_ARTIFACT_PATH
    category_classifier.MODEL_ARTIFACT_PATH = (
        artifact_dir / "category_classifier.joblib"
    )
    train_category_classifier(dataset_path=DATASET_PATH, artifact_dir=artifact_dir)
    category_classifier.load_category_model.cache_clear()
    try:
        yield
    finally:
        category_classifier.load_category_model.cache_clear()
        category_classifier.MODEL_ARTIFACT_PATH = original_artifact_path


def test_prediction_contains_category_probabilities_and_model_metadata() -> None:
    prediction = predict_category(
        "The parcel arrived three days after the delivery date."
    )

    assert prediction.category in tuple(ComplaintCategory)
    assert set(prediction.probabilities) == set(ComplaintCategory)
    assert math.isclose(sum(prediction.probabilities.values()), 1.0)
    assert prediction.top_probability == prediction.probabilities[prediction.category]
    assert prediction.model_name
    assert prediction.model_version


@pytest.mark.parametrize("text", ["", " ", "\n\t"])
def test_empty_complaint_text_is_rejected(text: str) -> None:
    with pytest.raises(ValueError, match="must not be empty"):
        predict_category(text)


def test_model_loading_returns_the_trained_pipeline() -> None:
    artifact = load_category_model()

    assert isinstance(artifact["pipeline"], Pipeline)
    assert set(artifact["categories"]) == set(CATEGORY_LABELS)
    assert set(artifact["pipeline"].named_steps["classifier"].classes_) == set(
        CATEGORY_LABELS
    )
