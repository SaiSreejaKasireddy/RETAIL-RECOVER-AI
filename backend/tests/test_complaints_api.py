from datetime import datetime
from decimal import Decimal
from uuid import uuid4

from fastapi.testclient import TestClient
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.models.base import utc_now
from app.models.complaints import Complaint, ComplaintHistory
from app.models.customer import Customer
from app.models.orders import Order


def complaint_payload(
    customer_id: int,
    *,
    order_id: int | None = None,
    channel: str = "web",
    priority: str = "normal",
    description: str | None = None,
) -> dict:
    return {
        "customer_id": customer_id,
        "order_id": order_id,
        "channel": channel,
        "subject": "Delivery concern",
        "description": description or f"Phase 4 test complaint {uuid4().hex}",
        "priority": priority,
    }


def create_complaint(
    client: TestClient,
    customer_id: int,
    *,
    order_id: int | None = None,
    channel: str = "web",
    priority: str = "normal",
) -> dict:
    response = client.post(
        "/api/v1/complaints",
        json=complaint_payload(
            customer_id,
            order_id=order_id,
            channel=channel,
            priority=priority,
        ),
    )
    assert response.status_code == 201
    return response.json()


def create_order_record(db: Session, customer_id: int) -> int:
    order = Order(
        customer_id=customer_id,
        order_number=f"PHASE4-ORDER-{uuid4().hex}",
        order_date=utc_now(),
        status="placed",
        total_amount=Decimal("10.00"),
        currency="USD",
    )
    db.add(order)
    db.commit()
    return order.id


def test_submit_complaint_records_creation_history(
    api_client: TestClient, customer_factory, db_session: Session
) -> None:
    customer_id = customer_factory()
    order_id = create_order_record(db_session, customer_id)

    response = api_client.post(
        "/api/v1/complaints",
        json=complaint_payload(customer_id, order_id=order_id),
    )

    assert response.status_code == 201
    complaint = response.json()
    assert complaint["status"] == "new"
    assert complaint["customer_id"] == customer_id
    assert complaint["order_id"] == order_id

    history = db_session.scalars(
        select(ComplaintHistory).where(
            ComplaintHistory.complaint_id == complaint["id"]
        )
    ).all()
    assert len(history) == 1
    assert history[0].event_type == "created"
    assert history[0].new_status == "new"


def test_complaint_rejects_missing_customer(
    api_client: TestClient,
) -> None:
    response = api_client.post(
        "/api/v1/complaints",
        json=complaint_payload(2_147_483_647),
    )

    assert response.status_code == 404


def test_complaint_rejects_missing_order(
    api_client: TestClient, customer_factory
) -> None:
    response = api_client.post(
        "/api/v1/complaints",
        json=complaint_payload(customer_factory(), order_id=2_147_483_647),
    )

    assert response.status_code == 404


def test_complaint_rejects_order_owned_by_another_customer(
    api_client: TestClient,
    customer_factory,
    db_session: Session,
) -> None:
    owner_customer_id = customer_factory()
    other_customer_id = customer_factory()
    order_id = create_order_record(db_session, owner_customer_id)

    response = api_client.post(
        "/api/v1/complaints",
        json=complaint_payload(other_customer_id, order_id=order_id),
    )

    assert response.status_code == 422
    assert response.json()["detail"] == (
        "The selected order does not belong to this customer."
    )


def test_get_complaint_and_missing_complaint(
    api_client: TestClient, customer_factory
) -> None:
    complaint = create_complaint(api_client, customer_factory())

    response = api_client.get(f"/api/v1/complaints/{complaint['id']}")

    assert response.status_code == 200
    assert response.json()["id"] == complaint["id"]
    assert api_client.get("/api/v1/complaints/2147483647").status_code == 404


def test_update_status_records_history_and_resolution_time(
    api_client: TestClient,
    customer_factory,
    db_session: Session,
) -> None:
    customer_id = customer_factory()
    complaint = create_complaint(api_client, customer_id)
    payload = complaint_payload(
        customer_id,
        channel="email",
        priority="high",
        description="Updated fixture complaint",
    )
    payload["status"] = "resolved"

    response = api_client.put(
        f"/api/v1/complaints/{complaint['id']}", json=payload
    )

    assert response.status_code == 200
    assert response.json()["status"] == "resolved"
    assert response.json()["resolved_at"] is not None
    history = db_session.scalars(
        select(ComplaintHistory)
        .where(ComplaintHistory.complaint_id == complaint["id"])
        .order_by(ComplaintHistory.id)
    ).all()
    assert [(entry.event_type, entry.previous_status, entry.new_status) for entry in history] == [
        ("created", None, "new"),
        ("status_changed", "new", "resolved"),
    ]


def test_complaint_list_filters_and_paginates(
    api_client: TestClient, customer_factory
) -> None:
    customer_id = customer_factory()
    other_customer_id = customer_factory()
    matching = create_complaint(
        api_client,
        customer_id,
        channel="email",
        priority="urgent",
    )
    other = create_complaint(
        api_client,
        customer_id,
        channel="web",
        priority="normal",
    )
    create_complaint(
        api_client,
        other_customer_id,
        channel="email",
        priority="urgent",
    )

    update_payload = complaint_payload(
        customer_id,
        channel="email",
        priority="urgent",
        description="Filtered status fixture",
    )
    update_payload["status"] = "in_progress"
    updated = api_client.put(
        f"/api/v1/complaints/{matching['id']}", json=update_payload
    )
    assert updated.status_code == 200

    response = api_client.get(
        "/api/v1/complaints",
        params={
            "page": 1,
            "page_size": 1,
            "status": "in_progress",
            "priority": "urgent",
            "channel": "email",
            "customer_id": customer_id,
        },
    )

    assert response.status_code == 200
    assert response.json()["total"] == 1
    assert response.json()["items"][0]["id"] == matching["id"]
    assert other["id"] != matching["id"]


def test_customer_complaint_history_paginates_and_sorts(
    api_client: TestClient, customer_factory
) -> None:
    customer_id = customer_factory()
    earlier = create_complaint(api_client, customer_id)
    later = create_complaint(
        api_client, customer_id, channel="phone", priority="high"
    )

    response = api_client.get(
        f"/api/v1/customers/{customer_id}/complaints",
        params={"page": 1, "page_size": 1},
    )

    assert response.status_code == 200
    assert response.json()["total"] == 2
    assert len(response.json()["items"]) == 1
    item = response.json()["items"][0]
    assert item["id"] == later["id"]
    assert item["status"] == "new"
    assert item["priority"] == "high"
    assert item["channel"] == "phone"
    assert item["received_at"] is not None
    assert item["resolved_at"] is None
    assert earlier["id"] != later["id"]


def test_customer_complaint_history_returns_404_for_missing_customer(
    api_client: TestClient,
) -> None:
    response = api_client.get("/api/v1/customers/2147483647/complaints")

    assert response.status_code == 404


def test_complaint_survives_customer_and_order_deletion(
    api_client: TestClient,
    customer_factory,
    db_session: Session,
) -> None:
    customer_id = customer_factory()
    order_id = create_order_record(db_session, customer_id)
    complaint = create_complaint(
        api_client, customer_id, order_id=order_id
    )

    db_session.execute(delete(Customer).where(Customer.id == customer_id))
    db_session.flush()
    db_session.expire_all()
    retained = db_session.get(Complaint, complaint["id"])
    assert retained is not None
    assert retained.customer_id is None

    db_session.execute(delete(Order).where(Order.id == order_id))
    db_session.flush()
    db_session.expire_all()
    retained = db_session.get(Complaint, complaint["id"])
    assert retained is not None
    assert retained.order_id is None
