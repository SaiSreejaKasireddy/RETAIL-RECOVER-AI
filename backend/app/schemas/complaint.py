from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator


class ComplaintCreate(BaseModel):
    customer_id: int = Field(gt=0)
    order_id: int | None = Field(default=None, gt=0)
    channel: str = Field(min_length=1, max_length=32)
    subject: str | None = Field(default=None, max_length=200)
    description: str = Field(min_length=1, max_length=10000)
    priority: str = Field(default="normal", min_length=1, max_length=32)

    @field_validator("channel", "priority", mode="before")
    @classmethod
    def strip_required_text(cls, value: object) -> object:
        return value.strip().lower() if isinstance(value, str) else value

    @field_validator("subject", "description", mode="before")
    @classmethod
    def strip_optional_text(cls, value: object) -> object:
        return value.strip() if isinstance(value, str) else value


class ComplaintUpdate(ComplaintCreate):
    status: str = Field(min_length=1, max_length=32)

    @field_validator("status", mode="before")
    @classmethod
    def normalize_status(cls, value: object) -> object:
        return value.strip().lower() if isinstance(value, str) else value


class ComplaintRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    customer_id: int | None
    order_id: int | None
    channel: str
    subject: str | None
    description: str
    status: str
    priority: str
    received_at: datetime
    resolved_at: datetime | None
    created_at: datetime
    updated_at: datetime


class ComplaintListResponse(BaseModel):
    items: list[ComplaintRead]
    total: int
    page: int
    page_size: int


class CustomerComplaintHistoryItem(BaseModel):
    id: int
    status: str
    priority: str
    channel: str
    received_at: datetime
    resolved_at: datetime | None


class CustomerComplaintHistoryResponse(BaseModel):
    items: list[CustomerComplaintHistoryItem]
    total: int
    page: int
    page_size: int
