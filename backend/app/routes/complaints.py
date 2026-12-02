from typing import NoReturn

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import ensure_customer_access, require_roles
from app.models.auth import User
from app.models.complaints import Complaint
from app.schemas.complaint import (
    ComplaintCreate,
    ComplaintListResponse,
    ComplaintRead,
    ComplaintUpdate,
    CustomerComplaintHistoryItem,
    CustomerComplaintHistoryResponse,
)
from app.services.complaint_service import (
    ComplaintNotFoundError,
    CustomerReferenceNotFoundError,
    OrderCustomerMismatchError,
    OrderReferenceNotFoundError,
    create_complaint,
    get_complaint,
    list_complaints,
    list_customer_complaints,
    update_complaint,
)

router = APIRouter(tags=["complaints"])
ALL_ROLES = ("customer", "support_agent", "department_manager", "admin")
STAFF_ROLES = ("support_agent", "department_manager", "admin")


def _raise_complaint_error(error: Exception) -> NoReturn:
    if isinstance(error, ComplaintNotFoundError):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Complaint not found."
        ) from error
    if isinstance(error, CustomerReferenceNotFoundError):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Customer not found."
        ) from error
    if isinstance(error, OrderReferenceNotFoundError):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Order not found."
        ) from error
    if isinstance(error, OrderCustomerMismatchError):
        raise HTTPException(
            status_code=422,
            detail="The selected order does not belong to this customer.",
        ) from error
    raise error


@router.post(
    "/api/v1/complaints",
    response_model=ComplaintRead,
    status_code=status.HTTP_201_CREATED,
)
def create_complaint_endpoint(
    complaint_data: ComplaintCreate,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(*ALL_ROLES)),
) -> Complaint:
    if "customer" in {role.name for role in user.roles}:
        ensure_customer_access(user, complaint_data.customer_id)
    try:
        return create_complaint(db, complaint_data)
    except (
        CustomerReferenceNotFoundError,
        OrderReferenceNotFoundError,
        OrderCustomerMismatchError,
    ) as error:
        _raise_complaint_error(error)


@router.get("/api/v1/complaints", response_model=ComplaintListResponse)
def list_complaints_endpoint(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    complaint_status: str | None = Query(default=None, alias="status", min_length=1, max_length=32),
    priority: str | None = Query(default=None, min_length=1, max_length=32),
    channel: str | None = Query(default=None, min_length=1, max_length=32),
    customer_id: int | None = Query(default=None, gt=0),
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(*ALL_ROLES)),
) -> ComplaintListResponse:
    if "customer" in {role.name for role in user.roles}:
        if customer_id is not None:
            ensure_customer_access(user, customer_id)
        customer_id = user.customer_id
        if customer_id is None:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Customer account is not linked to a customer record.",
            )
    try:
        complaints, total = list_complaints(
            db,
            page=page,
            page_size=page_size,
            status=complaint_status,
            priority=priority,
            channel=channel,
            customer_id=customer_id,
        )
    except CustomerReferenceNotFoundError as error:
        _raise_complaint_error(error)
    return ComplaintListResponse(
        items=complaints, total=total, page=page, page_size=page_size
    )


@router.get(
    "/api/v1/complaints/{complaint_id}", response_model=ComplaintRead
)
def get_complaint_endpoint(
    complaint_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(*ALL_ROLES)),
) -> Complaint:
    try:
        complaint = get_complaint(db, complaint_id)
        if "customer" in {role.name for role in user.roles}:
            ensure_customer_access(user, complaint.customer_id)
        return complaint
    except ComplaintNotFoundError as error:
        _raise_complaint_error(error)


@router.put(
    "/api/v1/complaints/{complaint_id}", response_model=ComplaintRead
)
def update_complaint_endpoint(
    complaint_id: int,
    complaint_data: ComplaintUpdate,
    db: Session = Depends(get_db),
    _: User = Depends(require_roles(*STAFF_ROLES)),
) -> Complaint:
    try:
        return update_complaint(db, complaint_id, complaint_data)
    except (
        ComplaintNotFoundError,
        CustomerReferenceNotFoundError,
        OrderReferenceNotFoundError,
        OrderCustomerMismatchError,
    ) as error:
        _raise_complaint_error(error)


@router.get(
    "/api/v1/customers/{customer_id}/complaints",
    response_model=CustomerComplaintHistoryResponse,
)
def list_customer_complaints_endpoint(
    customer_id: int,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(*ALL_ROLES)),
) -> CustomerComplaintHistoryResponse:
    ensure_customer_access(user, customer_id)
    try:
        complaints, total = list_customer_complaints(
            db, customer_id, page=page, page_size=page_size
        )
    except CustomerReferenceNotFoundError as error:
        _raise_complaint_error(error)

    return CustomerComplaintHistoryResponse(
        items=[
            CustomerComplaintHistoryItem(
                id=complaint.id,
                status=complaint.status,
                priority=complaint.priority,
                channel=complaint.channel,
                received_at=complaint.received_at,
                resolved_at=complaint.resolved_at,
            )
            for complaint in complaints
        ],
        total=total,
        page=page,
        page_size=page_size,
    )
