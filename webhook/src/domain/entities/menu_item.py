"""MenuItem domain entity."""

from dataclasses import dataclass

from src.domain.value_objects.money import Money


@dataclass(frozen=True, slots=True)
class MenuItem:
    """Represents a dish or beverage available on the restaurant menu."""

    id: int
    name: str
    category: str
    description: str
    price: Money
    availability: bool = True
