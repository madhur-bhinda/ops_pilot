from sqlalchemy import Numeric, String
from sqlalchemy.orm import Mapped, mapped_column, DeclarativeBase
from sqlalchemy import Numeric, String, UniqueConstraint

from decimal import Decimal

class Base(DeclarativeBase):
    pass


class OrderEntity(Base):
    __tablename__ = "orders"

    order_id: Mapped[str] = mapped_column(String, primary_key=True)
    customer_id: Mapped[str] = mapped_column(String, nullable=False)
    product_id: Mapped[str] = mapped_column(String, nullable=False)
    quantity: Mapped[int] = mapped_column(nullable=False)
    unit_price: Mapped[Decimal] = mapped_column(Numeric(precision=18, scale=2), nullable=False)
    total_amount: Mapped[Decimal] = mapped_column(Numeric(precision=18, scale=2), nullable=False)
    status: Mapped[str] = mapped_column(String, nullable=False)
    correlation_id: Mapped[str] = mapped_column(String, nullable=True)

class PaymentEntity(Base):
    __tablename__ = "payments"

    __table_args__ = (
        UniqueConstraint("order_id", name="uq_payments_order_id"),
    )
    
    payment_id: Mapped[str] = mapped_column(String, primary_key=True)
    order_id: Mapped[str] = mapped_column(String, nullable=False)
    amount: Mapped[Decimal] = mapped_column(Numeric(precision=18, scale=2), nullable=False)
    status: Mapped[str] = mapped_column(String, nullable=False)

