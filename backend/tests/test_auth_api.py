from datetime import UTC, datetime, timedelta
from uuid import uuid4

import jwt
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.auth import User


def register_payload() -> dict[str, str]:
    token = uuid4().hex
    return {
        "email": f"phase5-customer-{token}@example.com",
        "password": "secure-test-password-123",
        "first_name": "Phase Five",
        "last_name": "Customer",
    }


def test_register_creates_customer_role_and_hashed_password(
    api_client: TestClient, db_session: Session
) -> None:
    payload = register_payload()

    response = api_client.post("/api/v1/auth/register", json=payload)

    assert response.status_code == 201
    account = response.json()
    assert account["email"] == payload["email"]
    assert account["roles"] == ["customer"]
    assert account["customer_id"] is not None
    assert account["employee_id"] is None
    user = db_session.scalar(select(User).where(User.email == payload["email"]))
    assert user is not None
    assert user.password_hash != payload["password"]
    assert len(user.password_hash) > 40


def test_registration_rejects_duplicate_account(
    api_client: TestClient,
) -> None:
    payload = register_payload()
    assert api_client.post("/api/v1/auth/register", json=payload).status_code == 201

    response = api_client.post("/api/v1/auth/register", json=payload)

    assert response.status_code == 409


def test_registration_rejects_privileged_role_assignment(
    api_client: TestClient,
) -> None:
    payload = register_payload()
    payload["roles"] = ["admin"]
    payload["employee_id"] = 1

    response = api_client.post("/api/v1/auth/register", json=payload)

    assert response.status_code == 422


def test_login_returns_bearer_token_and_me_requires_valid_token(
    api_client: TestClient,
) -> None:
    payload = register_payload()
    api_client.post("/api/v1/auth/register", json=payload)

    response = api_client.post(
        "/api/v1/auth/login",
        json={"email": payload["email"], "password": payload["password"]},
    )

    assert response.status_code == 200
    token_response = response.json()
    assert token_response["token_type"] == "bearer"
    me = api_client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {token_response['access_token']}"},
    )
    assert me.status_code == 200
    assert me.json()["email"] == payload["email"]
    with TestClient(api_client.app) as unauthenticated_client:
        assert unauthenticated_client.get("/api/v1/auth/me").status_code == 401


def test_login_rejects_invalid_password(
    api_client: TestClient,
) -> None:
    payload = register_payload()
    api_client.post("/api/v1/auth/register", json=payload)

    response = api_client.post(
        "/api/v1/auth/login",
        json={"email": payload["email"], "password": "wrong-password"},
    )

    assert response.status_code == 401


def test_inactive_account_cannot_login_or_use_existing_token(
    api_client: TestClient, db_session: Session
) -> None:
    payload = register_payload()
    api_client.post("/api/v1/auth/register", json=payload)
    user = db_session.scalar(select(User).where(User.email == payload["email"]))
    assert user is not None
    token = api_client.post(
        "/api/v1/auth/login",
        json={"email": payload["email"], "password": payload["password"]},
    ).json()["access_token"]
    user.is_active = False
    db_session.commit()

    login = api_client.post(
        "/api/v1/auth/login",
        json={"email": payload["email"], "password": payload["password"]},
    )
    me = api_client.get(
        "/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"}
    )

    assert login.status_code == 401
    assert me.status_code == 401


def test_authentication_rejects_malformed_and_expired_tokens(
    api_client: TestClient,
) -> None:
    malformed = api_client.get(
        "/api/v1/auth/me", headers={"Authorization": "Bearer not-a-jwt"}
    )
    expired_token = jwt.encode(
        {"sub": "1", "exp": datetime.now(UTC) - timedelta(minutes=1)},
        "test-only-signing-key-not-for-production",
        algorithm="HS256",
    )
    expired = api_client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {expired_token}"},
    )

    assert malformed.status_code == 401
    assert expired.status_code == 401


def test_customer_cannot_update_complaints_or_read_another_customer(
    api_client: TestClient,
    auth_headers,
    customer_factory,
) -> None:
    owner_id = customer_factory()
    other_customer_id = customer_factory()
    owner_complaint = api_client.post(
        "/api/v1/complaints",
        json={
            "customer_id": owner_id,
            "channel": "web",
            "description": "Owned complaint",
        },
    ).json()
    other_complaint = api_client.post(
        "/api/v1/complaints",
        json={
            "customer_id": other_customer_id,
            "channel": "web",
            "description": "Private complaint",
        },
    ).json()
    customer_headers = auth_headers("customer", customer_id=owner_id)

    own = api_client.get(
        f"/api/v1/complaints/{owner_complaint['id']}",
        headers=customer_headers,
    )
    update = api_client.put(
        f"/api/v1/complaints/{owner_complaint['id']}",
        headers=customer_headers,
        json={
            "customer_id": owner_id,
            "channel": "web",
            "description": "Attempt to update complaint",
            "priority": "high",
            "status": "resolved",
        },
    )
    private = api_client.get(
        f"/api/v1/complaints/{other_complaint['id']}",
        headers=customer_headers,
    )
    history = api_client.get(
        f"/api/v1/customers/{other_customer_id}/complaints",
        headers=customer_headers,
    )

    assert own.status_code == 200
    assert update.status_code == 403
    assert private.status_code == 404
    assert history.status_code == 404


def test_customer_cannot_claim_another_customer_id_or_access_staff_routes(
    api_client: TestClient,
    auth_headers,
    customer_factory,
) -> None:
    owner_id = customer_factory()
    other_customer_id = customer_factory()
    customer_headers = auth_headers("customer", customer_id=owner_id)

    spoofed_complaint = api_client.post(
        "/api/v1/complaints",
        headers=customer_headers,
        json={
            "customer_id": other_customer_id,
            "channel": "web",
            "description": "Attempt to claim another record",
        },
    )
    staff_customer_list = api_client.get(
        "/api/v1/customers", headers=customer_headers
    )

    assert spoofed_complaint.status_code == 404
    assert staff_customer_list.status_code == 403
