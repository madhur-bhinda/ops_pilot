from decimal import Decimal
from enum import Enum

from pydantic import BaseModel, Field


class PaymentStatus(str, Enum):
    PENDING = "PENDING"
    SUCCESS = "SUCCESS"
    FAILED = "FAILED"


class CreatePaymentRequest(BaseModel):
    order_id: str
    amount: Decimal = Field(gt=0)


class Payment(BaseModel):
    payment_id: str
    order_id: str
    amount: Decimal
    status: PaymentStatus