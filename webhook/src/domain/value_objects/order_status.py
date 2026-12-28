"""Order lifecycle status values."""

from enum import StrEnum


class OrderStatus(StrEnum):
    """Canonical lifecycle statuses for customer orders."""

    PENDING = "pending"
    CONFIRMED = "confirmed"
    PREPARING = "preparing"
    COMPLETED = "completed"
    CANCELLED = "cancelled"
