from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import Boolean, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin

if TYPE_CHECKING:
    from app.models.complaints import (
        ComplaintAssignment,
        ComplaintAttachment,
        ComplaintHistory,
    )
    from app.models.recovery import Approval, RecoveryAction


class Department(TimestampMixin, Base):
    __tablename__ = "departments"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    code: Mapped[str] = mapped_column(String(32), nullable=False, unique=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False, unique=True)
    description: Mapped[str | None] = mapped_column(String(500))
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)

    employees: Mapped[list[Employee]] = relationship(
        back_populates="department", passive_deletes=True
    )
    assignments: Mapped[list[ComplaintAssignment]] = relationship(
        back_populates="department", passive_deletes="all"
    )


class Employee(TimestampMixin, Base):
    __tablename__ = "employees"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    department_id: Mapped[int] = mapped_column(
        ForeignKey("departments.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    employee_number: Mapped[str] = mapped_column(
        String(32), nullable=False, unique=True
    )
    full_name: Mapped[str] = mapped_column(String(200), nullable=False)
    email: Mapped[str] = mapped_column(String(254), nullable=False, unique=True)
    job_title: Mapped[str | None] = mapped_column(String(120))
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)

    department: Mapped[Department] = relationship(back_populates="employees")
    assignments: Mapped[list[ComplaintAssignment]] = relationship(
        back_populates="employee", foreign_keys="ComplaintAssignment.employee_id"
    )
    history_entries: Mapped[list[ComplaintHistory]] = relationship(
        back_populates="actor", foreign_keys="ComplaintHistory.actor_employee_id"
    )
    uploaded_attachments: Mapped[list[ComplaintAttachment]] = relationship(
        back_populates="uploaded_by",
        foreign_keys="ComplaintAttachment.uploaded_by_employee_id",
    )
    recovery_actions_created: Mapped[list[RecoveryAction]] = relationship(
        back_populates="created_by",
        foreign_keys="RecoveryAction.created_by_employee_id",
    )
    approvals_requested: Mapped[list[Approval]] = relationship(
        back_populates="requested_by",
        foreign_keys="Approval.requested_by_employee_id",
    )
    approvals_decided: Mapped[list[Approval]] = relationship(
        back_populates="decided_by",
        foreign_keys="Approval.decided_by_employee_id",
    )
