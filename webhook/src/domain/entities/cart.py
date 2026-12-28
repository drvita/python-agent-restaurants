"""Cart and CartItem domain entities."""

from dataclasses import dataclass, field
from decimal import Decimal

from src.domain.value_objects.money import Money


@dataclass(slots=True)
class CartItem:
    """Line item inside a customer's shopping cart."""

    menu_item_id: int
    name: str
    unit_price: Money
    quantity: int
    id: int | None = None

    def __post_init__(self) -> None:
        if self.quantity <= 0:
            raise ValueError("CartItem quantity must be greater than zero.")

    @property
    def subtotal(self) -> Money:
        return self.unit_price.multiply(self.quantity)


@dataclass(slots=True)
class Cart:
    """Aggregate representing a customer's active cart keyed by thread_id."""

    thread_id: str
    items: list[CartItem] = field(default_factory=list)

    @property
    def total(self) -> Money:
        currency = self.items[0].unit_price.currency if self.items else "MXN"
        total = Money(Decimal("0.00"), currency)
        for item in self.items:
            total = total + item.subtotal
        return total

    @property
    def item_count(self) -> int:
        return sum(item.quantity for item in self.items)

    @property
    def is_empty(self) -> bool:
        return len(self.items) == 0
