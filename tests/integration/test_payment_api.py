from decimal import Decimal
from uuid import uuid4

from fastapi.testclient import TestClient
from sqlalchemy import delete, func, select

from services.payment_service.app.database import SessionLocal
from services.payment_service.app.main import app
from services.payment_service.app.db_models import PaymentEntity

client = TestClient(app)


def cleanup_test_payment(order_id: str) -> None:
    with SessionLocal() as session:
        session.execute(
            delete(PaymentEntity).where(PaymentEntity.order_id == order_id)
        )
        session.commit()


def test_payment_api_idempotency():
    test_order_id = f"TEST-{uuid4()}"

    try:
        # 1. Initial payment (100.00 -> 200)
        response1 = client.post(
            "/payments",
            json={
                "order_id": test_order_id,
                "amount": "100.00",
            },
        )
        assert response1.status_code == 200
        data1 = response1.json()
        assert data1["order_id"] == test_order_id
        assert Decimal(str(data1["amount"])) == Decimal("100.00")

        # 2. Identical retry (100.00 -> 200, same payment_id)
        response2 = client.post(
            "/payments",
            json={
                "order_id": test_order_id,
                "amount": "100.00",
            },
        )
        assert response2.status_code == 200
        data2 = response2.json()
        assert data2["payment_id"] == data1["payment_id"]
        assert Decimal(str(data2["amount"])) == Decimal("100.00")

        # 3. Conflicting retry (200.00 -> 409 with PAYMENT_CONFLICT)
        response3 = client.post(
            "/payments",
            json={
                "order_id": test_order_id,
                "amount": "200.00",
            },
        )
        assert response3.status_code == 409
        error_data = response3.json()
        assert error_data["error"] == "PAYMENT_CONFLICT"
        assert error_data["message"] == "A payment already exists with a different amount."

        # 4. Verify PostgreSQL contains exactly one payment record
        with SessionLocal() as session:
            count = session.scalar(
                select(func.count())
                .select_from(PaymentEntity)
                .where(PaymentEntity.order_id == test_order_id)
            )
            assert count == 1

    finally:
        cleanup_test_payment(test_order_id)
