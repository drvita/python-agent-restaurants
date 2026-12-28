"""Money value object with exact Decimal arithmetic."""

from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal


@dataclass(frozen=True, slots=True)
class Money:
    """Immutable monetary amount with currency code."""

    amount: Decimal
    currency: str = "MXN"

    def __post_init__(self) -> None:
        normalized = Decimal(str(self.amount)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        if normalized < Decimal("0.00"):
            raise ValueError("Monetary amount cannot be negative.")
        object.__setattr__(self, "amount", normalized)
        object.__setattr__(self, "currency", self.currency.upper())

    def __add__(self, other: "Money") -> "Money":
        if self.currency != other.currency:
            raise ValueError(f"Currency mismatch: {self.currency} vs {other.currency}")
        return Money(self.amount + other.amount, self.currency)

    def multiply(self, factor: int) -> "Money":
        if factor < 0:
            raise ValueError("Multiplier cannot be negative.")
        return Money(self.amount * Decimal(factor), self.currency)

    def __float__(self) -> float:
        return float(self.amount)

    def format(self) -> str:
        return f"${self.amount:.2f} {self.currency}"
