from decimal import Decimal

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.base import utc_now
from app.models.complaints import Complaint, CustomerFeedback
from app.models.customer import Customer
from app.models.orders import Order


def customer_payload(data: dict[str, str], *, email: str | None = None) -> dict:
    return {
        "first_name": data["first_name"],
        "last_name": data["last_name"],
        "email": email or data["email"],
        "phone": data["phone"],
    }


def create_customer(api_client: TestClient, data: dict[str, str]) -> dict:
    response = api_client.post(
        "/api/v1/customers", json=customer_payload(data)
    )
    assert response.status_code == 201
    return response.json()


def test_create_customer(
    api_client: TestClient, customer_data: dict[str, str]
) -> None:
    response = api_client.post(
        "/api/v1/customers", json=customer_payload(customer_data)
    )

    assert response.status_code == 201
    assert response.json()["email"] == customer_data["email"]
    assert response.json()["first_name"] == customer_data["first_name"]
    assert response.json()["is_active"] is True


def test_list_customers_with_pagination(
    api_client: TestClient, customer_data: dict[str, str]
) -> None:
    customer = create_customer(api_client, customer_data)

    response = api_client.get("/api/v1/customers?page=1&page_size=1")

    assert response.status_code == 200
    assert response.json()["page"] == 1
    assert response.json()["page_size"] == 1
    assert response.json()["total"] >= 1
    assert response.json()["items"][0]["id"] == customer["id"]


def test_get_customer(
    api_client: TestClient, customer_data: dict[str, str]
) -> None:
    customer = create_customer(api_client, customer_data)

    response = api_client.get(f"/api/v1/customers/{customer['id']}")

    assert response.status_code == 200
    assert response.json()["id"] == customer["id"]
    assert response.json()["email"] == customer_data["email"]


def test_update_customer(
    api_client: TestClient, customer_data: dict[str, str]
) -> None:
    customer = create_customer(api_client, customer_data)
    payload = customer_payload(
        customer_data, email=customer_data["updated_email"]
    )
    payload["first_name"] = "Updated"
    payload["is_active"] = False

    response = api_client.put(
        f"/api/v1/customers/{customer['id']}", json=payload
    )

    assert response.status_code == 200
    assert response.json()["first_name"] == "Updated"
    assert response.json()["email"] == customer_data["updated_email"]
    assert response.json()["is_active"] is False


def test_duplicate_email_is_rejected(
    api_client: TestClient, customer_data: dict[str, str]
) -> None:
    create_customer(api_client, customer_data)

    response = api_client.post(
        "/api/v1/customers", json=customer_payload(customer_data)
    )

    assert response.status_code == 409
    assert response.json()["detail"] == "A customer with this email already exists."


def test_invalid_email_is_rejected(
    api_client: TestClient, customer_data: dict[str, str]
) -> None:
    payload = customer_payload(customer_data)
    payload["email"] = "not-an-email"

    response = api_client.post("/api/v1/customers", json=payload)

    assert response.status_code == 422


@pytest.mark.parametrize("method", ["get", "put", "delete"])
def test_missing_customer_returns_404(
    api_client: TestClient, customer_data: dict[str, str], method: str
) -> None:
    url = "/api/v1/customers/2147483647"
    if method == "put":
        response = api_client.put(
            url, json=customer_payload(customer_data)
        )
    else:
        response = getattr(api_client, method)(url)

    assert response.status_code == 404


def test_delete_customer_preserves_related_records(
    api_client: TestClient,
    customer_data: dict[str, str],
    db_session: Session,
) -> None:
    customer = create_customer(api_client, customer_data)
    order = Order(
        customer_id=customer["id"],
        order_number=customer_data["order_number"],
        order_date=utc_now(),
        status="placed",
        total_amount=Decimal("19.99"),
        currency="USD",
    )
    db_session.add(order)
    db_session.flush()
    complaint = Complaint(
        customer_id=customer["id"],
        order_id=order.id,
        channel="test",
        description=customer_data["complaint_description"],
    )
    db_session.add(complaint)
    db_session.flush()
    feedback = CustomerFeedback(
        complaint_id=complaint.id,
        customer_id=customer["id"],
        rating=5,
    )
    db_session.add(feedback)
    db_session.commit()
    order_id = order.id
    complaint_id = complaint.id
    feedback_id = feedback.id

    response = api_client.delete(f"/api/v1/customers/{customer['id']}")

    assert response.status_code == 204
    db_session.expire_all()
    assert db_session.get(Customer, customer["id"]) is None
    retained_order = db_session.get(Order, order_id)
    retained_complaint = db_session.get(Complaint, complaint_id)
    retained_feedback = db_session.get(CustomerFeedback, feedback_id)
    assert retained_order is not None and retained_order.customer_id is None
    assert retained_complaint is not None and retained_complaint.customer_id is None
    assert retained_feedback is not None and retained_feedback.customer_id is None
