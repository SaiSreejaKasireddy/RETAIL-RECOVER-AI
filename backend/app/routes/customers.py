from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import ensure_customer_access, require_roles
from app.models.auth import User
from app.models.customer import Customer
from app.schemas.customer import (
    CustomerCreate,
    CustomerListResponse,
    CustomerRead,
    CustomerUpdate,
)
from app.services.customer_service import (
    CustomerDeletionConflictError,
    CustomerNotFoundError,
    DuplicateCustomerEmailError,
    create_customer,
    delete_customer,
    get_customer,
    list_customers,
    update_customer,
)

router = APIRouter(prefix="/api/v1/customers", tags=["customers"])
STAFF_ROLES = ("support_agent", "department_manager", "admin")


@router.post(
    "",
    response_model=CustomerRead,
    status_code=status.HTTP_201_CREATED,
)
def create_customer_endpoint(
    customer_data: CustomerCreate,
    db: Session = Depends(get_db),
    _: User = Depends(require_roles(*STAFF_ROLES)),
) -> Customer:
    try:
        return create_customer(db, customer_data)
    except DuplicateCustomerEmailError as error:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A customer with this email already exists.",
        ) from error


@router.get("", response_model=CustomerListResponse)
def list_customers_endpoint(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
    _: User = Depends(require_roles(*STAFF_ROLES)),
) -> CustomerListResponse:
    customers, total = list_customers(db, page=page, page_size=page_size)
    return CustomerListResponse(
        items=customers,
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get("/{customer_id}", response_model=CustomerRead)
def get_customer_endpoint(
    customer_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("customer", *STAFF_ROLES)),
) -> Customer:
    ensure_customer_access(user, customer_id)
    try:
        return get_customer(db, customer_id)
    except CustomerNotFoundError as error:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Customer not found.",
        ) from error


@router.put("/{customer_id}", response_model=CustomerRead)
def update_customer_endpoint(
    customer_id: int,
    customer_data: CustomerUpdate,
    db: Session = Depends(get_db),
    _: User = Depends(require_roles("admin")),
) -> Customer:
    try:
        return update_customer(db, customer_id, customer_data)
    except CustomerNotFoundError as error:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Customer not found.",
        ) from error
    except DuplicateCustomerEmailError as error:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A customer with this email already exists.",
        ) from error


@router.delete(
    "/{customer_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    response_class=Response,
)
def delete_customer_endpoint(
    customer_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(require_roles("admin")),
) -> Response:
    try:
        delete_customer(db, customer_id)
    except CustomerNotFoundError as error:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Customer not found.",
        ) from error
    except CustomerDeletionConflictError as error:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Customer cannot be deleted while related records prevent deletion.",
        ) from error
    return Response(status_code=status.HTTP_204_NO_CONTENT)
