import json
from uuid import uuid4
import logging
import httpx
import time

from .models import CreateOrderRequest, Order, OrderStatus
from decimal import Decimal, ROUND_HALF_UP
from opentelemetry import trace

logger = logging.getLogger("uvicorn.error")
logging.basicConfig(level=logging.INFO)

import json
import logging
from pathlib import Path

logger = logging.getLogger("order_service")
logger.setLevel(logging.INFO)

Path("logs").mkdir(exist_ok=True)

file_handler = logging.FileHandler("logs/order_service.jsonl")
file_handler.setFormatter(logging.Formatter("%(message)s"))

logger.addHandler(file_handler)

class OrderService:
    def __init__(self, repository, payment_client):
        self.repository = repository
        self.payment_client = payment_client

    def create_order(self, request: CreateOrderRequest) -> Order:

        order_id = f"ORD-{uuid4()}"
        unit_price = request.unit_price.quantize(Decimal("0.01"), rounding= ROUND_HALF_UP)
        total_amount = (unit_price * request.quantity).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        correlation_id = str(uuid4())
        
        span = trace.get_current_span()

        span.set_attribute(
            "order.id",
            order_id,
        )

        span.set_attribute(
            "correlation.id",
            correlation_id,
        )
        order = Order(
            order_id=order_id,
            customer_id=request.customer_id,
            product_id=request.product_id,
            quantity=request.quantity,
            unit_price=unit_price,
            total_amount=total_amount,
            status=OrderStatus.CREATED,
            correlation_id=correlation_id,
        )
        self.repository.save(order)
        try:
            logger.info(
            json.dumps({
                "service": "order_service",
                "event": "payment_call_started",
                "correlation_id": correlation_id,
                "order_id": order.order_id,
            })
        )
            start = time.perf_counter()
            payment = self.payment_client.create_payment(
            order_id=order.order_id,
            amount=order.total_amount,
            correlation_id=correlation_id,
            )
            latency_ms = (time.perf_counter() - start) * 1000

            if payment["status"] == "SUCCESS":
                new_status = OrderStatus.PAID
            elif payment["status"] == "FAILED":
                new_status = OrderStatus.PAYMENT_FAILED
            else:
                new_status = OrderStatus.PAYMENT_PENDING

            updated_order = self.repository.update_status(
                order.order_id,
                new_status,
            )
            logger.info(json.dumps({
                "service": "order_service",
                "event": "payment_call_succeeded",
                "correlation_id": correlation_id,
                "order_id": order.order_id,
                "latency_ms": round(latency_ms, 2),
            }))
        except (httpx.RequestError, httpx.HTTPStatusError) as exc:
            latency_ms = (time.perf_counter() - start) * 1000
            logger.error(json.dumps({
                "service": "order_service",
                "event": "payment_call_failed",
                "correlation_id": correlation_id,
                "order_id": order.order_id,
                "error_type": type(exc).__name__,
                "error": str(exc),
                "latency_ms": round(latency_ms, 2),
            }))

            updated_order = self.repository.update_status(
                order.order_id,
                OrderStatus.PAYMENT_FAILED,
            )
        return updated_order