from decimal import Decimal
from enum import Enum

from pydantic import BaseModel, Field

class OrderStatus(str, Enum):
    CREATED = "CREATED"
    PAYMENT_PENDING = "PAYMENT_PENDING"
    PAID = "PAID"
    PAYMENT_FAILED = "PAYMENT_FAILED"
    
class CreateOrderRequest(BaseModel):
    customer_id: str
    product_id: str
    quantity: int = Field(gt=0)
    unit_price: Decimal = Field(gt=0)

class Order(BaseModel):
    order_id: str
    customer_id: str
    product_id: str
    quantity: int
    unit_price: Decimal
    total_amount: Decimal
    status: OrderStatus
    correlation_id: str | None = None