from abc import ABC, abstractmethod

from services.order_service.app.db_models import PaymentEntity

from .models import Payment, PaymentStatus
from sqlalchemy.exc import IntegrityError
from psycopg.errors import UniqueViolation
from .exceptions import DuplicatePaymentError

class PaymentRepository(ABC):

    @abstractmethod
    def save(self, payment: Payment) -> Payment:
        pass

    @abstractmethod
    def get_by_id(self, payment_id: str) -> Payment | None:
        pass

    @abstractmethod
    def get_by_order_id(self, order_id: str) -> Payment | None:
        pass

class InMemoryPaymentRepository(PaymentRepository):
    
    def __init__(self):
        self.payments = {}

    def save(self, payment: Payment) -> Payment:
        self.payments[payment.payment_id] = payment
        return payment

    def get_by_id(self, payment_id: str) -> Payment | None:
        return self.payments.get(payment_id)

    def get_by_order_id(self, order_id: str) -> Payment | None:
        for payment in self.payments.values():
            if payment.order_id == order_id:
                return payment
        return None

    def update_status(
        self,
        payment_id: str,
        status: PaymentStatus,
    ) -> Payment | None:
        payment = self.payments.get(payment_id)

        if payment is None:
            return None

        payment.status = status
        self.payments[payment_id] = payment
        return payment

class PostgresPaymentRepository(PaymentRepository):
    
    def __init__(self, session):
        self.session = session

    def save(self, payment: Payment) -> Payment:
        entity = PaymentEntity(
            payment_id=payment.payment_id,
            order_id=payment.order_id,
            amount=payment.amount,
            status=payment.status,
        )
        try:
            self.session.add(entity)
            self.session.commit()
            return payment
        except IntegrityError as exc:
            self.session.rollback()
            if (
                isinstance(exc.orig, UniqueViolation)
                and exc.orig.diag.constraint_name == "uq_payments_order_id"
            ):
                raise DuplicatePaymentError(
                    f"Payment already exists for order_id={payment.order_id}"
                ) from exc
            raise
        except Exception:
            self.session.rollback()
            raise

    def get_by_id(self, payment_id: str) -> Payment | None:
        entity = self.session.get(PaymentEntity, payment_id)

        if entity is None:
            return None

        return Payment(payment_id=entity.payment_id,
                       order_id = entity.order_id,
                       amount = entity.amount,
                       status = entity.status)
    
    def get_by_order_id(self, order_id: str) -> Payment | None:
        entity = (self.session.query(PaymentEntity).filter(PaymentEntity.order_id == order_id)
                  .first())

        if entity is None:
            return None

        return Payment(payment_id=entity.payment_id,
                       order_id = entity.order_id,
                       amount = entity.amount,
                       status = entity.status)

    def update_status(
            self,
            payment_id: str,
            status: PaymentStatus,
        ) -> Payment | None:
        entity = self.session.get(PaymentEntity, payment_id)

        if entity is None:
            return None

        entity.status = status.value

        try:
            self.session.commit()
            self.session.refresh(entity)
        except Exception:
            self.session.rollback()
            raise

        return Payment(
            payment_id=entity.payment_id,
            order_id=entity.order_id,
            amount=entity.amount,
            status=PaymentStatus(entity.status),
        )

from threading import Barrier

class ConcurrentPaymentRepository(PostgresPaymentRepository):

    def __init__(self, session, barrier):
        super().__init__(session)
        self.barrier = barrier

    def get_by_order_id(self, order_id):
        existing = super().get_by_order_id(order_id)
        self.barrier.wait(timeout=5)
        return existing