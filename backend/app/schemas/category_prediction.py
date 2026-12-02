from pydantic import BaseModel, Field

from app.ml.category_taxonomy import ComplaintCategory


class CategoryPrediction(BaseModel):
    category: ComplaintCategory
    probabilities: dict[ComplaintCategory, float]
    top_probability: float = Field(ge=0, le=1)
    model_name: str
    model_version: str
