from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from app.models.auth import Role, User
from app.models.customer import Customer
from app.schemas.auth import LoginRequest, RegisterRequest
from app.security import create_access_token, hash_password, verify_password


class DuplicateAccountError(Exception):
    pass


class InvalidCredentialsError(Exception):
    pass


def register_customer(db: Session, data: RegisterRequest) -> User:
    if db.scalar(select(User.id).where(User.email == data.email)) is not None:
        raise DuplicateAccountError
    if db.scalar(
        select(Customer.id).where(Customer.email == data.email)
    ) is not None:
        raise DuplicateAccountError

    role = db.scalar(select(Role).where(Role.name == "customer"))
    if role is None:
        raise RuntimeError("Required customer role is missing; apply the auth migration.")

    customer = Customer(
        first_name=data.first_name,
        last_name=data.last_name,
        email=data.email,
        phone=data.phone,
    )
    user = User(
        email=data.email,
        password_hash=hash_password(data.password),
        customer=customer,
        roles=[role],
    )
    db.add(user)
    try:
        db.commit()
    except IntegrityError as error:
        db.rollback()
        raise DuplicateAccountError from error
    db.refresh(user)
    return user


def authenticate_user(db: Session, data: LoginRequest) -> tuple[User, str]:
    user = db.scalar(
        select(User)
        .options(selectinload(User.roles))
        .where(User.email == data.email)
    )
    if (
        user is None
        or not user.is_active
        or not verify_password(data.password, user.password_hash)
    ):
        raise InvalidCredentialsError
    return user, create_access_token(user.id)
