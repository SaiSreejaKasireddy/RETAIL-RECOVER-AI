from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import TYPE_CHECKING, Any

from sqlalchemy import DateTime, ForeignKey, Integer, JSON, Numeric, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin, utc_now

if TYPE_CHECKING:
    from app.models.complaints import Complaint, ComplaintAnalysis
    from app.models.organization import Employee


class RecoveryAction(TimestampMixin, Base):
    __tablename__ = "recovery_actions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    complaint_id: Mapped[int] = mapped_column(
        ForeignKey("complaints.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    recommended_by_analysis_id: Mapped[int | None] = mapped_column(
        ForeignKey("complaint_analyses.id", ondelete="SET NULL"), index=True
    )
    created_by_employee_id: Mapped[int | None] = mapped_column(
        ForeignKey("employees.id", ondelete="SET NULL"), index=True
    )
    action_type: Mapped[str] = mapped_column(String(48), nullable=False)
    source: Mapped[str] = mapped_column(String(32), nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="proposed")
    amount: Mapped[Decimal | None] = mapped_column(Numeric(12, 2))
    currency: Mapped[str | None] = mapped_column(String(3))
    action_details: Mapped[dict[str, Any] | None] = mapped_column(JSON)

    complaint: Mapped[Complaint] = relationship(back_populates="recovery_actions")
    created_by: Mapped[Employee | None] = relationship(
        back_populates="recovery_actions_created",
        foreign_keys=[created_by_employee_id],
    )
    approvals: Mapped[list[Approval]] = relationship(
        back_populates="recovery_action", passive_deletes="all"
    )


class Approval(Base):
    __tablename__ = "approvals"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    complaint_id: Mapped[int] = mapped_column(
        ForeignKey("complaints.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    recovery_action_id: Mapped[int | None] = mapped_column(
        ForeignKey("recovery_actions.id", ondelete="SET NULL"), index=True
    )
    requested_by_employee_id: Mapped[int | None] = mapped_column(
        ForeignKey("employees.id", ondelete="SET NULL"), index=True
    )
    decided_by_employee_id: Mapped[int | None] = mapped_column(
        ForeignKey("employees.id", ondelete="SET NULL"), index=True
    )
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="pending")
    request_notes: Mapped[str | None] = mapped_column(Text)
    decision_notes: Mapped[str | None] = mapped_column(Text)
    requested_at: Mapped[datetime] = mapped_column(
        DateTime(), nullable=False, default=utc_now
    )
    decided_at: Mapped[datetime | None] = mapped_column(DateTime())

    complaint: Mapped[Complaint] = relationship(back_populates="approvals")
    recovery_action: Mapped[RecoveryAction | None] = relationship(
        back_populates="approvals"
    )
    requested_by: Mapped[Employee | None] = relationship(
        back_populates="approvals_requested",
        foreign_keys=[requested_by_employee_id],
    )
    decided_by: Mapped[Employee | None] = relationship(
        back_populates="approvals_decided",
        foreign_keys=[decided_by_employee_id],
    )
