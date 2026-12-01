from decimal import ROUND_HALF_UP, Decimal
from uuid import uuid4

from .models import CreatePaymentRequest, Payment, PaymentStatus


class PaymentService:

    def __init__(self, repository):
        self.repository = repository

    def create_payment(self, request: CreatePaymentRequest) -> Payment:
        existing = self.repository.get_by_order_id(request.order_id)
        if existing is not None:
            return existing

        payment_id = f"PAY-{uuid4()}"

        amount = request.amount.quantize(
            Decimal("0.01"),
            rounding=ROUND_HALF_UP,
        )

        payment = Payment(
            payment_id=payment_id,
            order_id=request.order_id,
            amount=amount,
            status=PaymentStatus.PENDING,
        )

        self.repository.save(payment)

        # Simulated payment processing for now
        payment.status = PaymentStatus.SUCCESS

        return self.repository.update_status(
            payment.payment_id,
            PaymentStatus.SUCCESS,
        )
        