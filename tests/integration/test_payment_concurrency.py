from threading import Barrier
from concurrent.futures import ThreadPoolExecutor
from uuid import uuid4
from decimal import Decimal
import pytest

from services.payment_service.app.database import SessionLocal
from services.payment_service.app.exceptions import PaymentConflictError
from services.payment_service.app.repository import PostgresPaymentRepository
from services.payment_service.app.payment_service import PaymentService
from services.payment_service.app.models import CreatePaymentRequest
from sqlalchemy.exc import IntegrityError
from sqlalchemy import func, select, delete
from services.order_service.app.db_models import PaymentEntity


class ConcurrentPaymentRepository(PostgresPaymentRepository):

    def __init__(self, session, barrier):
        super().__init__(session)
        self.barrier = barrier
        self.has_waited = False

    def get_by_order_id(self, order_id):
        existing = super().get_by_order_id(order_id)
        if not self.has_waited:
            self.has_waited = True
            self.barrier.wait(timeout=5)
        return existing


def execute_payment(request: CreatePaymentRequest, barrier: Barrier):
    # Create a new database session using a context manager (auto-closes on exit)
    with SessionLocal() as session:
        # Create ConcurrentPaymentRepository
        repo = ConcurrentPaymentRepository(session, barrier)

        # Create PaymentService
        service = PaymentService(repo)

        # Execute create_payment()
        return service.create_payment(request)

def cleanup_test_payment(order_id: str):
    with SessionLocal() as session:
        session.execute(
            delete(PaymentEntity).where(PaymentEntity.order_id == order_id)
        )
        session.commit()


def test_concurrent_payment_creation():
    barrier = Barrier(2)

    request = CreatePaymentRequest(
        order_id=f"TEST-{uuid4()}",
        amount=Decimal("100.00"),
    )
    try:
        with ThreadPoolExecutor(max_workers=2) as executor:
            future1 = executor.submit(execute_payment, request, barrier)
            future2 = executor.submit(execute_payment, request, barrier)

            results , errors = [], []
            for future in (future1, future2):
                try:
                    result = future.result()
                    results.append(result)
                except IntegrityError as exc:
                    errors.append(exc)


            assert len(errors) == 0, f"Unexpected errors: {errors}"
            assert len(results) == 2
            assert results[0].payment_id == results[1].payment_id
            assert results[0].amount == results[1].amount

        with SessionLocal() as session:
            # Count payment records for request.order_id
            stmt = (
                select(func.count())
                .select_from(PaymentEntity)
                .where(PaymentEntity.order_id == request.order_id)
            )
            count = session.scalar(stmt)

            # Assert that the count is exactly 1
            assert count == 1, f"Expected 1 payment record, found {count}"

    finally:
        cleanup_test_payment(request.order_id)



def test_sequential_payment_conflict():
    test_order_id = f"TEST-{uuid4()}"

    first_request = CreatePaymentRequest(
        order_id=test_order_id,
        amount=Decimal("100.00"),
    )
    conflicting_request = CreatePaymentRequest(
        order_id=test_order_id,
        amount=Decimal("200.00"),
    )

    try:
        with SessionLocal() as session:
            repository = PostgresPaymentRepository(session)
            service = PaymentService(repository)

            # 1. Create initial payment for $100.00
            created = service.create_payment(first_request)
            assert created.amount == Decimal("100.00")

            # 2. Retry same order_id with conflicting $200.00 amount -> raises PaymentConflictError
            with pytest.raises(PaymentConflictError) as exc_info:
                service.create_payment(conflicting_request)

            assert test_order_id in str(exc_info.value)

        # 3. Verify original payment in PostgreSQL was untouched and no duplicate was inserted
        with SessionLocal() as session:
            count = session.scalar(
                select(func.count())
                .select_from(PaymentEntity)
                .where(PaymentEntity.order_id == test_order_id)
            )
            assert count == 1

            persisted = session.scalar(
                select(PaymentEntity).where(PaymentEntity.order_id == test_order_id)
            )
            assert persisted is not None
            assert persisted.payment_id == created.payment_id
            assert persisted.amount == Decimal("100.00")

    finally:
        cleanup_test_payment(test_order_id)

def test_concurrent_payment_conflict():
    barrier = Barrier(2)
    test_order_id = f"TEST-{uuid4()}"

    request1 = CreatePaymentRequest(
        order_id=test_order_id,
        amount=Decimal("100.00"),
    )
    request2 = CreatePaymentRequest(
        order_id=test_order_id,
        amount=Decimal("200.00"),
    )

    successes = []
    errors = []

    try:
        with ThreadPoolExecutor(max_workers=2) as executor:
            future1 = executor.submit(execute_payment, request1, barrier)
            future2 = executor.submit(execute_payment, request2, barrier)

            for future in (future1, future2):
                try:
                    successes.append(future.result())
                except PaymentConflictError as exc:
                    errors.append(exc)

        # 1. Exactly one request succeeds
        assert len(successes) == 1
        winning_payment = successes[0]

        # 2. Exactly one request raises PaymentConflictError
        assert len(errors) == 1
        assert isinstance(errors[0], PaymentConflictError)

        with SessionLocal() as session:
            # 3. Exactly one payment record exists in PostgreSQL
            count = session.scalar(
                select(func.count())
                .select_from(PaymentEntity)
                .where(PaymentEntity.order_id == test_order_id)
            )
            assert count == 1

            persisted = session.scalar(
                select(PaymentEntity).where(PaymentEntity.order_id == test_order_id)
            )
            assert persisted is not None

            # 4. The persisted amount matches the successful request's amount
            assert persisted.amount == winning_payment.amount
            assert persisted.amount in (request1.amount, request2.amount)

            # 5. The persisted payment ID matches the successful response
            assert persisted.payment_id == winning_payment.payment_id

    finally:
        cleanup_test_payment(test_order_id)