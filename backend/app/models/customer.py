from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import Boolean, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin

if TYPE_CHECKING:
    from app.models.complaints import Complaint, CustomerFeedback
    from app.models.orders import Order


class Customer(TimestampMixin, Base):
    __tablename__ = "customers"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    first_name: Mapped[str] = mapped_column(String(100), nullable=False)
    last_name: Mapped[str] = mapped_column(String(100), nullable=False)
    email: Mapped[str | None] = mapped_column(String(254), unique=True)
    phone: Mapped[str | None] = mapped_column(String(32), index=True)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)

    orders: Mapped[list[Order]] = relationship(
        back_populates="customer", passive_deletes=True
    )
    complaints: Mapped[list[Complaint]] = relationship(
        back_populates="customer", passive_deletes=True
    )
    feedback: Mapped[list[CustomerFeedback]] = relationship(
        back_populates="customer", passive_deletes=True
    )
