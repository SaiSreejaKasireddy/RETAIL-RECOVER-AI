from datetime import datetime
from decimal import Decimal
from uuid import uuid4

from fastapi.testclient import TestClient


def order_payload(
    customer_id: int,
    *,
    order_number: str | None = None,
    status: str = "placed",
) -> dict:
    return {
        "customer_id": customer_id,
        "order_number": order_number or f"PHASE4-ORDER-{uuid4().hex}",
        "order_date": "2026-01-15T10:00:00+05:30",
        "status": status,
        "total_amount": "19.95",
        "currency": "usd",
    }


def create_order(
    client: TestClient, customer_id: int, *, status: str = "placed"
) -> dict:
    response = client.post(
        "/api/v1/orders",
        json=order_payload(customer_id, status=status),
    )
    assert response.status_code == 201
    return response.json()


def test_create_and_retrieve_order(
    api_client: TestClient, customer_factory
) -> None:
    customer_id = customer_factory()
    payload = order_payload(customer_id)

    created = api_client.post("/api/v1/orders", json=payload)

    assert created.status_code == 201
    order = created.json()
    assert order["customer_id"] == customer_id
    assert order["currency"] == "USD"
    assert Decimal(order["total_amount"]) == Decimal("19.95")
    assert datetime.fromisoformat(order["order_date"]) == datetime(
        2026, 1, 15, 4, 30
    )

    retrieved = api_client.get(f"/api/v1/orders/{order['id']}")

    assert retrieved.status_code == 200
    assert retrieved.json()["order_number"] == payload["order_number"]


def test_list_orders_with_pagination_and_filters(
    api_client: TestClient, customer_factory
) -> None:
    customer_id = customer_factory()
    other_customer_id = customer_factory()
    create_order(api_client, customer_id, status="placed")
    latest = create_order(api_client, customer_id, status="shipped")
    create_order(api_client, other_customer_id, status="shipped")

    response = api_client.get(
        "/api/v1/orders",
        params={
            "page": 1,
            "page_size": 1,
            "customer_id": customer_id,
            "status": "shipped",
        },
    )

    assert response.status_code == 200
    assert response.json()["total"] == 1
    assert response.json()["items"][0]["id"] == latest["id"]

    customer_orders = api_client.get(
        f"/api/v1/customers/{customer_id}/orders",
        params={"page": 1, "page_size": 1},
    )
    assert customer_orders.status_code == 200
    assert customer_orders.json()["total"] == 2
    assert len(customer_orders.json()["items"]) == 1


def test_update_order_details_and_status(
    api_client: TestClient, customer_factory
) -> None:
    customer_id = customer_factory()
    order = create_order(api_client, customer_id)
    payload = order_payload(
        customer_id,
        order_number=f"PHASE4-UPDATED-{uuid4().hex}",
        status="delivered",
    )
    payload["total_amount"] = "23.50"

    response = api_client.put(f"/api/v1/orders/{order['id']}", json=payload)

    assert response.status_code == 200
    assert response.json()["status"] == "delivered"
    assert response.json()["order_number"] == payload["order_number"]
    assert Decimal(response.json()["total_amount"]) == Decimal("23.50")


def test_duplicate_order_number_is_rejected(
    api_client: TestClient, customer_factory
) -> None:
    customer_id = customer_factory()
    payload = order_payload(customer_id)
    assert api_client.post("/api/v1/orders", json=payload).status_code == 201

    response = api_client.post("/api/v1/orders", json=payload)

    assert response.status_code == 409


def test_invalid_customer_reference_is_rejected(
    api_client: TestClient,
) -> None:
    response = api_client.post(
        "/api/v1/orders",
        json=order_payload(2_147_483_647),
    )

    assert response.status_code == 404


def test_customer_order_list_rejects_missing_customer(
    api_client: TestClient,
) -> None:
    response = api_client.get("/api/v1/customers/2147483647/orders")

    assert response.status_code == 404
