from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.customer import Customer
from app.schemas.customer import CustomerCreate, CustomerUpdate


class CustomerNotFoundError(Exception):
    pass


class DuplicateCustomerEmailError(Exception):
    pass


class CustomerDeletionConflictError(Exception):
    pass


def _email_exists(
    db: Session, email: str | None, *, excluding_customer_id: int | None = None
) -> bool:
    if email is None:
        return False

    statement = select(Customer.id).where(Customer.email == email)
    if excluding_customer_id is not None:
        statement = statement.where(Customer.id != excluding_customer_id)
    return db.scalar(statement) is not None


def _commit_customer(
    db: Session, customer: Customer, *, email: str | None
) -> Customer:
    try:
        db.commit()
    except IntegrityError as error:
        db.rollback()
        if _email_exists(db, email, excluding_customer_id=customer.id):
            raise DuplicateCustomerEmailError from error
        raise

    db.refresh(customer)
    return customer


def create_customer(db: Session, data: CustomerCreate) -> Customer:
    email = str(data.email) if data.email is not None else None
    if _email_exists(db, email):
        raise DuplicateCustomerEmailError

    customer = Customer(
        first_name=data.first_name,
        last_name=data.last_name,
        email=email,
        phone=data.phone,
    )
    db.add(customer)
    return _commit_customer(db, customer, email=email)


def list_customers(
    db: Session, *, page: int, page_size: int
) -> tuple[list[Customer], int]:
    total = db.scalar(select(func.count()).select_from(Customer)) or 0
    statement = (
        select(Customer)
        .order_by(Customer.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    return list(db.scalars(statement).all()), total


def get_customer(db: Session, customer_id: int) -> Customer:
    customer = db.get(Customer, customer_id)
    if customer is None:
        raise CustomerNotFoundError
    return customer


def update_customer(
    db: Session, customer_id: int, data: CustomerUpdate
) -> Customer:
    customer = get_customer(db, customer_id)
    email = str(data.email) if data.email is not None else None
    if _email_exists(db, email, excluding_customer_id=customer_id):
        raise DuplicateCustomerEmailError

    customer.first_name = data.first_name
    customer.last_name = data.last_name
    customer.email = email
    customer.phone = data.phone
    customer.is_active = data.is_active
    return _commit_customer(db, customer, email=email)


def delete_customer(db: Session, customer_id: int) -> None:
    customer = get_customer(db, customer_id)
    db.delete(customer)
    try:
        db.commit()
    except IntegrityError as error:
        db.rollback()
        raise CustomerDeletionConflictError from error
