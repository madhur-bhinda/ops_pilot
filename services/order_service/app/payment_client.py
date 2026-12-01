import time
import logging
import json
import httpx

logger = logging.getLogger("payment_client")
logging.basicConfig(level=logging.INFO)

class PaymentClient:
    def __init__(self, base_url: str):
        self.base_url = base_url

    def create_payment(self, order_id: str, amount, correlation_id):
        max_attempts = 3

        for attempt in range(1, max_attempts + 1):
            try:
                logger.info(json.dumps({
                        "service": "order_service",
                        "event": "payment_attempt",
                        "correlation_id": correlation_id,
                        "order_id": order_id,
                        "attempt": attempt,
                        "max_attempts": max_attempts,
                    }))
                response = httpx.post(
                    f"{self.base_url}/payments",
                    json={
                        "order_id": order_id,
                        "amount": str(amount),
                    },
                    headers={
                    "X-Correlation-ID": correlation_id,
                },
                    timeout=5.0,
                )

                response.raise_for_status()
                return response.json()
            except httpx.RequestError as exc:
                if attempt == max_attempts:
                    raise
                logger.warning(json.dumps({
                    "service": "order_service",
                    "event": "payment_retry",
                    "correlation_id": correlation_id,
                    "order_id": order_id,
                    "attempt": attempt,
                    "error_type": type(exc).__name__,
                    "error": str(exc),
                }))
                
                time.sleep(0.5)
                