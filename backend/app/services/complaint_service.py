from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.base import utc_now
from app.models.complaints import Complaint, ComplaintHistory
from app.models.customer import Customer
from app.models.orders import Order
from app.schemas.complaint import ComplaintCreate, ComplaintUpdate


class ComplaintNotFoundError(Exception):
    pass


class CustomerReferenceNotFoundError(Exception):
    pass


class OrderReferenceNotFoundError(Exception):
    pass


class OrderCustomerMismatchError(Exception):
    pass


def _validate_references(
    db: Session, *, customer_id: int, order_id: int | None
) -> None:
    if db.get(Customer, customer_id) is None:
        raise CustomerReferenceNotFoundError
    if order_id is None:
        return

    order = db.get(Order, order_id)
    if order is None:
        raise OrderReferenceNotFoundError
    if order.customer_id != customer_id:
        raise OrderCustomerMismatchError


def create_complaint(db: Session, data: ComplaintCreate) -> Complaint:
    _validate_references(
        db, customer_id=data.customer_id, order_id=data.order_id
    )
    complaint = Complaint(
        customer_id=data.customer_id,
        order_id=data.order_id,
        channel=data.channel,
        subject=data.subject,
        description=data.description,
        priority=data.priority,
        status="new",
    )
    db.add(complaint)
    try:
        db.flush()
        db.add(
            ComplaintHistory(
                complaint_id=complaint.id,
                event_type="created",
                new_status=complaint.status,
            )
        )
        db.commit()
    except IntegrityError:
        db.rollback()
        _validate_references(
            db, customer_id=data.customer_id, order_id=data.order_id
        )
        raise
    db.refresh(complaint)
    return complaint


def list_complaints(
    db: Session,
    *,
    page: int,
    page_size: int,
    status: str | None,
    priority: str | None,
    channel: str | None,
    customer_id: int | None,
) -> tuple[list[Complaint], int]:
    statement = select(Complaint)
    count_statement = select(func.count()).select_from(Complaint)

    if customer_id is not None:
        if db.get(Customer, customer_id) is None:
            raise CustomerReferenceNotFoundError
        statement = statement.where(Complaint.customer_id == customer_id)
        count_statement = count_statement.where(
            Complaint.customer_id == customer_id
        )
    if status is not None:
        statement = statement.where(Complaint.status == status)
        count_statement = count_statement.where(Complaint.status == status)
    if priority is not None:
        statement = statement.where(Complaint.priority == priority)
        count_statement = count_statement.where(Complaint.priority == priority)
    if channel is not None:
        statement = statement.where(Complaint.channel == channel)
        count_statement = count_statement.where(Complaint.channel == channel)

    total = db.scalar(count_statement) or 0
    statement = (
        statement.order_by(Complaint.received_at.desc(), Complaint.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    return list(db.scalars(statement).all()), total


def get_complaint(db: Session, complaint_id: int) -> Complaint:
    complaint = db.get(Complaint, complaint_id)
    if complaint is None:
        raise ComplaintNotFoundError
    return complaint


def update_complaint(
    db: Session, complaint_id: int, data: ComplaintUpdate
) -> Complaint:
    complaint = get_complaint(db, complaint_id)
    _validate_references(
        db, customer_id=data.customer_id, order_id=data.order_id
    )

    previous_status = complaint.status
    complaint.customer_id = data.customer_id
    complaint.order_id = data.order_id
    complaint.channel = data.channel
    complaint.subject = data.subject
    complaint.description = data.description
    complaint.priority = data.priority
    complaint.status = data.status
    if data.status in {"resolved", "closed"}:
        if previous_status not in {"resolved", "closed"}:
            complaint.resolved_at = utc_now()
    elif previous_status in {"resolved", "closed"}:
        complaint.resolved_at = None

    try:
        if previous_status != complaint.status:
            db.add(
                ComplaintHistory(
                    complaint_id=complaint.id,
                    event_type="status_changed",
                    previous_status=previous_status,
                    new_status=complaint.status,
                )
            )
        db.commit()
    except IntegrityError:
        db.rollback()
        _validate_references(
            db, customer_id=data.customer_id, order_id=data.order_id
        )
        raise

    db.refresh(complaint)
    return complaint


def list_customer_complaints(
    db: Session, customer_id: int, *, page: int, page_size: int
) -> tuple[list[Complaint], int]:
    if db.get(Customer, customer_id) is None:
        raise CustomerReferenceNotFoundError
    statement = select(Complaint).where(Complaint.customer_id == customer_id)
    count_statement = (
        select(func.count())
        .select_from(Complaint)
        .where(Complaint.customer_id == customer_id)
    )
    total = db.scalar(count_statement) or 0
    statement = (
        statement.order_by(Complaint.received_at.desc(), Complaint.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    return list(db.scalars(statement).all()), total
