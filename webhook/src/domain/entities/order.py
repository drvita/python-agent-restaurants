"""Order and OrderItem domain entities."""

from dataclasses import dataclass, field
from datetime import UTC, datetime

from src.domain.value_objects.channel_type import ChannelType
from src.domain.value_objects.money import Money
from src.domain.value_objects.order_status import OrderStatus


@dataclass(frozen=True, slots=True)
class OrderItem:
    """Immutable snapshot of an item purchased in an order."""

    menu_item_id: int
    name: str
    unit_price: Money
    quantity: int
    subtotal: Money
    id: int | None = None


@dataclass(slots=True)
class Order:
    """Confirmed customer order aggregate."""

    thread_id: str
    channel: ChannelType
    customer_name: str
    total: Money
    status: OrderStatus = OrderStatus.CONFIRMED
    notes: str = ""
    items: list[OrderItem] = field(default_factory=list)
    id: int | None = None
    created_at: datetime = field(default_factory=lambda: datetime.now(UTC))
