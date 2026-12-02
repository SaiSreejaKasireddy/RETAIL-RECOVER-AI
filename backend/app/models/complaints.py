from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import TYPE_CHECKING, Any

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Integer,
    JSON,
    Numeric,
    SmallInteger,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin, utc_now

if TYPE_CHECKING:
    from app.models.customer import Customer
    from app.models.organization import Department, Employee
    from app.models.orders import Order
    from app.models.recovery import Approval, RecoveryAction


class Complaint(TimestampMixin, Base):
    __tablename__ = "complaints"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    customer_id: Mapped[int | None] = mapped_column(
        ForeignKey("customers.id", ondelete="SET NULL"), index=True
    )
    order_id: Mapped[int | None] = mapped_column(
        ForeignKey("orders.id", ondelete="SET NULL"), index=True
    )
    channel: Mapped[str] = mapped_column(String(32), nullable=False)
    subject: Mapped[str | None] = mapped_column(String(200))
    description: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="new")
    priority: Mapped[str] = mapped_column(String(32), nullable=False, default="normal")
    received_at: Mapped[datetime] = mapped_column(
        DateTime(), nullable=False, default=utc_now, index=True
    )
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime())

    customer: Mapped[Customer | None] = relationship(back_populates="complaints")
    order: Mapped[Order | None] = relationship(back_populates="complaints")
    analyses: Mapped[list[ComplaintAnalysis]] = relationship(
        back_populates="complaint", passive_deletes="all"
    )
    assignments: Mapped[list[ComplaintAssignment]] = relationship(
        back_populates="complaint", passive_deletes="all"
    )
    recovery_actions: Mapped[list[RecoveryAction]] = relationship(
        back_populates="complaint", passive_deletes="all"
    )
    approvals: Mapped[list[Approval]] = relationship(
        back_populates="complaint", passive_deletes="all"
    )
    history_entries: Mapped[list[ComplaintHistory]] = relationship(
        back_populates="complaint", passive_deletes="all"
    )
    attachments: Mapped[list[ComplaintAttachment]] = relationship(
        back_populates="complaint", passive_deletes="all"
    )
    feedback: Mapped[list[CustomerFeedback]] = relationship(
        back_populates="complaint", passive_deletes="all"
    )


class ComplaintAnalysis(Base):
    __tablename__ = "complaint_analyses"
    __table_args__ = (
        CheckConstraint(
            "model_confidence IS NULL OR "
            "(model_confidence >= 0 AND model_confidence <= 1)",
            name="model_confidence_range",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    complaint_id: Mapped[int] = mapped_column(
        ForeignKey("complaints.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    category: Mapped[str | None] = mapped_column(String(80))
    sentiment: Mapped[str | None] = mapped_column(String(32))
    severity: Mapped[str | None] = mapped_column(String(32))
    business_risk: Mapped[str | None] = mapped_column(String(32))
    model_confidence: Mapped[Decimal | None] = mapped_column(Numeric(5, 4))
    model_name: Mapped[str | None] = mapped_column(String(120))
    model_version: Mapped[str | None] = mapped_column(String(80))
    analysis_details: Mapped[dict[str, Any] | None] = mapped_column(JSON)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(), nullable=False, default=utc_now
    )

    complaint: Mapped[Complaint] = relationship(back_populates="analyses")


class ComplaintAssignment(Base):
    __tablename__ = "complaint_assignments"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    complaint_id: Mapped[int] = mapped_column(
        ForeignKey("complaints.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    department_id: Mapped[int] = mapped_column(
        ForeignKey("departments.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    employee_id: Mapped[int | None] = mapped_column(
        ForeignKey("employees.id", ondelete="SET NULL"), index=True
    )
    assigned_at: Mapped[datetime] = mapped_column(
        DateTime(), nullable=False, default=utc_now
    )
    unassigned_at: Mapped[datetime | None] = mapped_column(DateTime())
    notes: Mapped[str | None] = mapped_column(Text)

    complaint: Mapped[Complaint] = relationship(back_populates="assignments")
    department: Mapped[Department] = relationship(back_populates="assignments")
    employee: Mapped[Employee | None] = relationship(
        back_populates="assignments", foreign_keys=[employee_id]
    )


class ComplaintHistory(Base):
    __tablename__ = "complaint_history"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    complaint_id: Mapped[int] = mapped_column(
        ForeignKey("complaints.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    actor_employee_id: Mapped[int | None] = mapped_column(
        ForeignKey("employees.id", ondelete="SET NULL"), index=True
    )
    event_type: Mapped[str] = mapped_column(String(64), nullable=False)
    previous_status: Mapped[str | None] = mapped_column(String(32))
    new_status: Mapped[str | None] = mapped_column(String(32))
    details: Mapped[dict[str, Any] | None] = mapped_column(JSON)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(), nullable=False, default=utc_now
    )

    complaint: Mapped[Complaint] = relationship(back_populates="history_entries")
    actor: Mapped[Employee | None] = relationship(
        back_populates="history_entries", foreign_keys=[actor_employee_id]
    )


class ComplaintAttachment(Base):
    __tablename__ = "complaint_attachments"
    __table_args__ = (
        CheckConstraint("size_bytes >= 0", name="size_nonnegative"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    complaint_id: Mapped[int] = mapped_column(
        ForeignKey("complaints.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    uploaded_by_employee_id: Mapped[int | None] = mapped_column(
        ForeignKey("employees.id", ondelete="SET NULL"), index=True
    )
    storage_key: Mapped[str] = mapped_column(String(512), nullable=False)
    original_filename: Mapped[str] = mapped_column(String(255), nullable=False)
    media_type: Mapped[str | None] = mapped_column(String(127))
    size_bytes: Mapped[int] = mapped_column(BigInteger, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(), nullable=False, default=utc_now
    )

    complaint: Mapped[Complaint] = relationship(back_populates="attachments")
    uploaded_by: Mapped[Employee | None] = relationship(
        back_populates="uploaded_attachments",
        foreign_keys=[uploaded_by_employee_id],
    )


class CustomerFeedback(Base):
    __tablename__ = "customer_feedback"
    __table_args__ = (
        CheckConstraint("rating >= 1 AND rating <= 5", name="rating_range"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    complaint_id: Mapped[int] = mapped_column(
        ForeignKey("complaints.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    customer_id: Mapped[int | None] = mapped_column(
        ForeignKey("customers.id", ondelete="SET NULL"), index=True
    )
    rating: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    comments: Mapped[str | None] = mapped_column(Text)
    submitted_at: Mapped[datetime] = mapped_column(
        DateTime(), nullable=False, default=utc_now
    )

    complaint: Mapped[Complaint] = relationship(back_populates="feedback")
    customer: Mapped[Customer | None] = relationship(back_populates="feedback")
