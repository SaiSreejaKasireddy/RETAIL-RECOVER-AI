from collections.abc import Iterator
import os
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

os.environ["JWT_SECRET_KEY"] = "test-only-signing-key-not-for-production"

from app.database import engine, get_db
from app.models.auth import Role, User
from app.main import app
from app.models.customer import Customer
from app.security import create_access_token, hash_password


@pytest.fixture
def mysql_test_connection():
    with engine.connect() as connection:
        transaction = connection.begin()
        try:
            yield connection
        finally:
            if transaction.is_active:
                transaction.rollback()


@pytest.fixture
def test_session_factory(mysql_test_connection) -> sessionmaker[Session]:
    return sessionmaker(
        bind=mysql_test_connection,
        autoflush=False,
        join_transaction_mode="create_savepoint",
    )


@pytest.fixture
def api_client(test_session_factory) -> Iterator[TestClient]:
    previous_overrides = app.dependency_overrides.copy()

    with test_session_factory() as db:
        admin_role = db.scalar(select(Role).where(Role.name == "admin"))
        if admin_role is None:
            raise RuntimeError("The test database is missing seeded roles.")
        admin = User(
            email=f"phase5-admin-{uuid4().hex}@example.com",
            password_hash=hash_password("test-only-admin-password"),
            roles=[admin_role],
        )
        db.add(admin)
        db.commit()
        token = create_access_token(admin.id)

    def override_get_db() -> Iterator[Session]:
        with test_session_factory() as db:
            yield db

    app.dependency_overrides[get_db] = override_get_db
    try:
        with TestClient(app, headers={"Authorization": f"Bearer {token}"}) as client:
            yield client
    finally:
        app.dependency_overrides.clear()
        app.dependency_overrides.update(previous_overrides)


@pytest.fixture
def db_session(test_session_factory) -> Iterator[Session]:
    with test_session_factory() as db:
        yield db


@pytest.fixture
def customer_factory(db_session: Session):
    def create_customer() -> int:
        customer = Customer(
            first_name="Phase Four",
            last_name="Test Fixture",
            email=f"phase4-test-{uuid4().hex}@example.com",
        )
        db_session.add(customer)
        db_session.commit()
        return customer.id

    return create_customer


@pytest.fixture
def customer_data():
    token = uuid4().hex
    return {
        "email": f"phase4-customer-{token}@example.com",
        "updated_email": f"phase4-customer-updated-{token}@example.com",
        "first_name": "Phase Four",
        "last_name": "Test Fixture",
        "phone": "+15550102030",
        "order_number": f"PHASE4-ORDER-{token}",
        "complaint_description": f"Phase 4 test complaint {token}",
    }


@pytest.fixture
def auth_headers(test_session_factory):
    def create_headers(role_name: str, *, customer_id: int | None = None) -> dict[str, str]:
        with test_session_factory() as db:
            role = db.scalar(select(Role).where(Role.name == role_name))
            if role is None:
                raise RuntimeError(f"The test database is missing the {role_name} role.")
            user = User(
                email=f"phase5-{role_name}-{uuid4().hex}@example.com",
                password_hash=hash_password("test-only-user-password"),
                customer_id=customer_id,
                roles=[role],
            )
            db.add(user)
            db.commit()
            token = create_access_token(user.id)
        return {"Authorization": f"Bearer {token}"}

    return create_headers
