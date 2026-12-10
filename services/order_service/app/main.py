from fastapi import Depends, FastAPI, HTTPException
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from services.common.logging_config import configure_logging
from services.common.telemetry import configure_telemetry

from .database import get_db
from .models import CreateOrderRequest
from .order_service import OrderService
from .payment_client import PaymentClient
from .repository import PostgresOrderRepository
import os
from services.common.metrics import configure_metrics
from services.common.readiness import check_database

logger = configure_logging(
    "order_service",
    "logs/order_service.jsonl",
)

PAYMENT_SERVICE_URL = os.getenv(
    "PAYMENT_SERVICE_URL",
    "http://127.0.0.1:8001",
)

app = FastAPI(title="Order Service")
configure_metrics(app)

configure_telemetry(
    app,
    "order-service",
    instrument_httpx=True,
)


@app.get("/health")
def health():
    return {"status": "healthy"}

@app.get("/ready")
def ready(db: Session = Depends(get_db)):
    try:
        # Perform a simple database check
        db.execute(text("SELECT 1"))
        return {"status": "ready"}
    except SQLAlchemyError as e:
        logger.error(f"Error occurred while checking readiness: {e}")
        raise HTTPException(status_code=503, detail="Service not ready") from e

@app.post("/orders")
def create_order(
    request: CreateOrderRequest,
    db: Session = Depends(get_db),
):
    payment_client = PaymentClient(
        PAYMENT_SERVICE_URL
    )

    repository = PostgresOrderRepository(db)
    order_service = OrderService(
        repository,
        payment_client,
    )

    return order_service.create_order(request)


@app.get("/orders/{order_id}")
def get_order(
    order_id: str,
    db: Session = Depends(get_db),
):
    repository = PostgresOrderRepository(db)

    order = repository.get_by_id(order_id)

    if order is None:
        raise HTTPException(
            status_code=404,
            detail="Order not found",
        )

    return order