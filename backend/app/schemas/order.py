from datetime import UTC, datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field, field_validator


class OrderFields(BaseModel):
    customer_id: int = Field(gt=0)
    order_number: str = Field(min_length=1, max_length=64)
    order_date: datetime
    status: str = Field(min_length=1, max_length=32)
    total_amount: Decimal = Field(ge=0, max_digits=12, decimal_places=2)
    currency: str = Field(pattern=r"^[A-Za-z]{3}$")

    @field_validator("order_number", "status", mode="before")
    @classmethod
    def strip_required_text(cls, value: object) -> object:
        return value.strip() if isinstance(value, str) else value

    @field_validator("currency", mode="before")
    @classmethod
    def normalize_currency(cls, value: object) -> object:
        return value.strip().upper() if isinstance(value, str) else value

    @field_validator("status")
    @classmethod
    def normalize_status(cls, value: str) -> str:
        return value.lower()

    @field_validator("order_date")
    @classmethod
    def normalize_order_date(cls, value: datetime) -> datetime:
        if value.tzinfo is not None:
            return value.astimezone(UTC).replace(tzinfo=None)
        return value


class OrderCreate(OrderFields):
    status: str = Field(default="placed", min_length=1, max_length=32)


class OrderUpdate(OrderFields):
    pass


class OrderRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    customer_id: int | None
    order_number: str
    order_date: datetime
    status: str
    total_amount: Decimal
    currency: str
    created_at: datetime
    updated_at: datetime


class OrderListResponse(BaseModel):
    items: list[OrderRead]
    total: int
    page: int
    page_size: int
