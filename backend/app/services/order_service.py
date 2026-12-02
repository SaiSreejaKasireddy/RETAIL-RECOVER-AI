from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.customer import Customer
from app.models.orders import Order
from app.schemas.order import OrderCreate, OrderUpdate


class OrderNotFoundError(Exception):
    pass


class CustomerReferenceNotFoundError(Exception):
    pass


class DuplicateOrderNumberError(Exception):
    pass


def _validate_customer(db: Session, customer_id: int) -> None:
    if db.get(Customer, customer_id) is None:
        raise CustomerReferenceNotFoundError


def _order_number_exists(
    db: Session, order_number: str, *, excluding_order_id: int | None = None
) -> bool:
    statement = select(Order.id).where(Order.order_number == order_number)
    if excluding_order_id is not None:
        statement = statement.where(Order.id != excluding_order_id)
    return db.scalar(statement) is not None


def _commit_order(
    db: Session, order: Order, *, order_number: str
) -> Order:
    try:
        db.commit()
    except IntegrityError as error:
        db.rollback()
        if _order_number_exists(
            db, order_number, excluding_order_id=order.id
        ):
            raise DuplicateOrderNumberError from error
        raise

    db.refresh(order)
    return order


def create_order(db: Session, data: OrderCreate) -> Order:
    _validate_customer(db, data.customer_id)
    if _order_number_exists(db, data.order_number):
        raise DuplicateOrderNumberError

    order = Order(
        customer_id=data.customer_id,
        order_number=data.order_number,
        order_date=data.order_date,
        status=data.status,
        total_amount=data.total_amount,
        currency=data.currency,
    )
    db.add(order)
    return _commit_order(db, order, order_number=data.order_number)


def list_orders(
    db: Session,
    *,
    page: int,
    page_size: int,
    customer_id: int | None,
    status: str | None,
    order_number: str | None,
) -> tuple[list[Order], int]:
    statement = select(Order)
    count_statement = select(func.count()).select_from(Order)

    if customer_id is not None:
        _validate_customer(db, customer_id)
        statement = statement.where(Order.customer_id == customer_id)
        count_statement = count_statement.where(Order.customer_id == customer_id)
    if status is not None:
        statement = statement.where(Order.status == status)
        count_statement = count_statement.where(Order.status == status)
    if order_number is not None:
        statement = statement.where(Order.order_number == order_number)
        count_statement = count_statement.where(Order.order_number == order_number)

    total = db.scalar(count_statement) or 0
    statement = (
        statement.order_by(Order.order_date.desc(), Order.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    return list(db.scalars(statement).all()), total


def get_order(db: Session, order_id: int) -> Order:
    order = db.get(Order, order_id)
    if order is None:
        raise OrderNotFoundError
    return order


def update_order(db: Session, order_id: int, data: OrderUpdate) -> Order:
    order = get_order(db, order_id)
    _validate_customer(db, data.customer_id)
    if _order_number_exists(
        db, data.order_number, excluding_order_id=order_id
    ):
        raise DuplicateOrderNumberError

    order.customer_id = data.customer_id
    order.order_number = data.order_number
    order.order_date = data.order_date
    order.status = data.status
    order.total_amount = data.total_amount
    order.currency = data.currency
    return _commit_order(db, order, order_number=data.order_number)


def list_customer_orders(
    db: Session, customer_id: int, *, page: int, page_size: int
) -> tuple[list[Order], int]:
    _validate_customer(db, customer_id)
    return list_orders(
        db,
        page=page,
        page_size=page_size,
        customer_id=customer_id,
        status=None,
        order_number=None,
    )
