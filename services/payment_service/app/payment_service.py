from decimal import ROUND_HALF_UP, Decimal
from uuid import uuid4

from .exceptions import DuplicatePaymentError, PaymentConflictError

from .models import CreatePaymentRequest, Payment, PaymentStatus


class PaymentService:

    def __init__(self, repository):
        self.repository = repository

    def _normalize_amount(self, amount: Decimal) -> Decimal:
        return amount.quantize(
            Decimal("0.01"),
            rounding=ROUND_HALF_UP,
        )

    def _validate_existing_payment(
        self,
        existing: Payment,
        normalized_amount: Decimal,
    ) -> Payment:
        if existing.amount != normalized_amount:
            raise PaymentConflictError(
                f"Conflicting payment amount for order_id={existing.order_id}: "
                f"existing={existing.amount}, requested={normalized_amount}"
            )
        return existing

    def create_payment(self, request: CreatePaymentRequest) -> Payment:

        normalized_amount = self._normalize_amount(request.amount)
        existing = self.repository.get_by_order_id(request.order_id)
        if existing is not None:
            return self._validate_existing_payment(existing, normalized_amount)

        payment_id = f"PAY-{uuid4()}"

        payment = Payment(
            payment_id=payment_id,
            order_id=request.order_id,
            amount=normalized_amount,
            status=PaymentStatus.PENDING,
        )

        try:
            self.repository.save(payment)
        except DuplicatePaymentError:
            existing = self.repository.get_by_order_id(request.order_id)
            if existing is None:
                raise
            return self._validate_existing_payment(existing, normalized_amount)

        # Simulated payment processing for now
        payment.status = PaymentStatus.SUCCESS

        return self.repository.update_status(
            payment.payment_id,
            PaymentStatus.SUCCESS,
        )
