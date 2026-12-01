from abc import ABC, abstractmethod

from .db_models import OrderEntity

from .models import Order, OrderStatus


class OrderRepository(ABC):

    @abstractmethod
    def save(self, order: Order) -> Order:
        pass

    @abstractmethod
    def get_by_id(self, order_id: str) -> Order | None:
        pass

    @abstractmethod
    def update_status(self, order_id: str, status: OrderStatus) -> Order | None:
        pass

class InMemoryOrderRepository(OrderRepository):
    
    def __init__(self):
        self.orders: dict[str, Order] = {}

    def save(self, order: Order) -> Order:
        self.orders[order.order_id] = order
        return order

    def get_by_id(self, order_id: str) -> Order | None:
        return self.orders.get(order_id)

    def update_status(self, order_id, status):
        order = self.orders.get(order_id)
        if order is None:
            return None
        order.status = status
        self.orders[order_id] = order
        return order
    
class PostgresOrderRepository(OrderRepository):
    
    def __init__(self, session):
        self.session = session

    def save(self, order: Order) -> Order:
        entity = OrderEntity(
            order_id=order.order_id,
            customer_id=order.customer_id,
            product_id=order.product_id,
            quantity=order.quantity,
            unit_price=order.unit_price,
            total_amount=order.total_amount,
            status=order.status.value,
            correlation_id=order.correlation_id
        )
        try:
            self.session.add(entity)
            self.session.commit()
        except Exception:
            self.session.rollback()
            raise 
        return order

    def get_by_id(self, order_id: str) -> Order | None:
        entity = self.session.get(OrderEntity, order_id)

        if entity is None:
            return None

        return Order(
            order_id=entity.order_id,
            customer_id=entity.customer_id,
            product_id=entity.product_id,
            quantity=entity.quantity,
            unit_price=entity.unit_price,
            total_amount=entity.total_amount,
            status=OrderStatus(entity.status),
            correlation_id=entity.correlation_id
        )

    def update_status(self, order_id: str, status: OrderStatus) -> Order | None:
        entity = self.session.get(OrderEntity, order_id)
        if entity is None:
            return None

        entity.status = status.value
        try:
            self.session.commit()
        except Exception:
            self.session.rollback()
            raise 

        return Order(
            order_id=entity.order_id,
            customer_id=entity.customer_id,
            product_id=entity.product_id,
            quantity=entity.quantity,
            unit_price=entity.unit_price,
            total_amount=entity.total_amount,
            status=OrderStatus(entity.status),
            correlation_id = entity.correlation_id
        )