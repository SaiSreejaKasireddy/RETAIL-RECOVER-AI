from typing import NoReturn

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import ensure_customer_access, require_roles
from app.models.auth import User
from app.models.orders import Order
from app.schemas.order import OrderCreate, OrderListResponse, OrderRead, OrderUpdate
from app.services.order_service import (
    CustomerReferenceNotFoundError,
    DuplicateOrderNumberError,
    OrderNotFoundError,
    create_order,
    get_order,
    list_customer_orders,
    list_orders,
    update_order,
)

router = APIRouter(tags=["orders"])
ALL_ROLES = ("customer", "support_agent", "department_manager", "admin")
STAFF_ROLES = ("support_agent", "department_manager", "admin")


def _raise_order_error(error: Exception) -> NoReturn:
    if isinstance(error, OrderNotFoundError):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Order not found."
        ) from error
    if isinstance(error, CustomerReferenceNotFoundError):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Customer not found."
        ) from error
    if isinstance(error, DuplicateOrderNumberError):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An order with this order number already exists.",
        ) from error
    raise error


@router.post(
    "/api/v1/orders",
    response_model=OrderRead,
    status_code=status.HTTP_201_CREATED,
)
def create_order_endpoint(
    order_data: OrderCreate,
    db: Session = Depends(get_db),
    _: User = Depends(require_roles(*STAFF_ROLES)),
) -> Order:
    try:
        return create_order(db, order_data)
    except (
        OrderNotFoundError,
        CustomerReferenceNotFoundError,
        DuplicateOrderNumberError,
    ) as error:
        _raise_order_error(error)


@router.get("/api/v1/orders", response_model=OrderListResponse)
def list_orders_endpoint(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    customer_id: int | None = Query(default=None, gt=0),
    order_status: str | None = Query(default=None, alias="status", min_length=1, max_length=32),
    order_number: str | None = Query(default=None, min_length=1, max_length=64),
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(*ALL_ROLES)),
) -> OrderListResponse:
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
        orders, total = list_orders(
            db,
            page=page,
            page_size=page_size,
            customer_id=customer_id,
            status=order_status,
            order_number=order_number,
        )
    except CustomerReferenceNotFoundError as error:
        _raise_order_error(error)
    return OrderListResponse(
        items=orders, total=total, page=page, page_size=page_size
    )


@router.get("/api/v1/orders/{order_id}", response_model=OrderRead)
def get_order_endpoint(
    order_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(*ALL_ROLES)),
) -> Order:
    try:
        order = get_order(db, order_id)
        if "customer" in {role.name for role in user.roles}:
            ensure_customer_access(user, order.customer_id)
        return order
    except OrderNotFoundError as error:
        _raise_order_error(error)


@router.put("/api/v1/orders/{order_id}", response_model=OrderRead)
def update_order_endpoint(
    order_id: int,
    order_data: OrderUpdate,
    db: Session = Depends(get_db),
    _: User = Depends(require_roles(*STAFF_ROLES)),
) -> Order:
    try:
        return update_order(db, order_id, order_data)
    except (
        OrderNotFoundError,
        CustomerReferenceNotFoundError,
        DuplicateOrderNumberError,
    ) as error:
        _raise_order_error(error)


@router.get(
    "/api/v1/customers/{customer_id}/orders",
    response_model=OrderListResponse,
)
def list_customer_orders_endpoint(
    customer_id: int,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(*ALL_ROLES)),
) -> OrderListResponse:
    ensure_customer_access(user, customer_id)
    try:
        orders, total = list_customer_orders(
            db, customer_id, page=page, page_size=page_size
        )
    except CustomerReferenceNotFoundError as error:
        _raise_order_error(error)
    return OrderListResponse(
        items=orders, total=total, page=page, page_size=page_size
    )
