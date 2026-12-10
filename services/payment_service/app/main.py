import json

from fastapi import Depends, FastAPI, Header, HTTPException
from sqlalchemy.orm import Session

from services.common.logging_config import configure_logging
from services.common.readiness import check_database
from services.common.telemetry import configure_telemetry

from .database import get_db
from .models import CreatePaymentRequest
from .payment_service import PaymentService
from .repository import PostgresPaymentRepository
from opentelemetry import trace
from services.common.metrics import configure_metrics

logger = configure_logging(
    "payment_service",
    "logs/payment_service.jsonl",
)

app = FastAPI(title="Payment Service")
configure_metrics(app)

configure_telemetry(
    app,
    "payment-service",
)


@app.get("/health")
def health():
    return {"status": "healthy"}

@app.get("/ready")
def ready(db: Session = Depends(get_db)):
    if check_database(db):
        return {"status": "ready"}
    raise HTTPException(status_code=503, detail="Service not ready")

@app.post("/payments")
def create_payment(
    request: CreatePaymentRequest,
    session: Session = Depends(get_db),
    correlation_id: str | None = Header(
        default=None,
        alias="X-Correlation-ID",
    ),
):

    span = trace.get_current_span()

    span.set_attribute(
        "order.id",
        request.order_id,
    )

    if correlation_id:
        span.set_attribute(
            "correlation.id",
            correlation_id,
        )

    logger.info(
        json.dumps({
            "service": "payment_service",
            "event": "payment_request_received",
            "correlation_id": correlation_id,
            "order_id": request.order_id,
        })
    )

    repository = PostgresPaymentRepository(
        session
    )

    payment_service = PaymentService(
        repository
    )

    return payment_service.create_payment(
        request
    )


@app.get("/payments/order/{order_id}")
def get_payment_by_order(
    order_id: str,
    db: Session = Depends(get_db),
):
    repository = PostgresPaymentRepository(db)

    payment = repository.get_by_order_id(
        order_id
    )

    if payment is None:
        raise HTTPException(
            status_code=404,
            detail="Payment not found",
        )

    return payment