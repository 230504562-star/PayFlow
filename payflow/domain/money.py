"""Money value object.

Amounts are stored as integers in *minor units* (cents / kuruş) to avoid
floating-point rounding errors. See docs/adr/0006-money-in-minor-units.md.
"""
from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP

from .exceptions import ValidationError

SUPPORTED_CURRENCIES = ("USD", "EUR", "TRY")


@dataclass(frozen=True)
class Money:
    amount_minor: int
    currency: str

    def __post_init__(self) -> None:
        if self.currency not in SUPPORTED_CURRENCIES:
            raise ValidationError(
                f"Unsupported currency '{self.currency}'. "
                f"Supported: {', '.join(SUPPORTED_CURRENCIES)}"
            )
        if not isinstance(self.amount_minor, int):
            raise ValidationError("Money amount must be an integer number of minor units")

    # ---- factories -------------------------------------------------------
    @classmethod
    def of(cls, amount: str | int | float | Decimal, currency: str) -> "Money":
        """Create Money from a human amount such as "25.50"."""
        try:
            value = Decimal(str(amount))
        except (InvalidOperation, ValueError):
            raise ValidationError(f"Invalid amount: {amount!r}")
        if not value.is_finite():
            raise ValidationError(f"Invalid amount: {amount!r}")
        if value.as_tuple().exponent < -2:  # type: ignore[operator]
            raise ValidationError("Amount cannot have more than 2 decimal places")
        minor = int((value * 100).quantize(Decimal("1"), rounding=ROUND_HALF_UP))
        return cls(minor, currency.upper())

    @classmethod
    def zero(cls, currency: str) -> "Money":
        return cls(0, currency)

    # ---- arithmetic ------------------------------------------------------
    def _check(self, other: "Money") -> None:
        if self.currency != other.currency:
            raise ValidationError("Cannot combine amounts in different currencies")

    def __add__(self, other: "Money") -> "Money":
        self._check(other)
        return Money(self.amount_minor + other.amount_minor, self.currency)

    def __sub__(self, other: "Money") -> "Money":
        self._check(other)
        return Money(self.amount_minor - other.amount_minor, self.currency)

    def __lt__(self, other: "Money") -> bool:
        self._check(other)
        return self.amount_minor < other.amount_minor

    def __le__(self, other: "Money") -> bool:
        self._check(other)
        return self.amount_minor <= other.amount_minor

    def __gt__(self, other: "Money") -> bool:
        self._check(other)
        return self.amount_minor > other.amount_minor

    def __ge__(self, other: "Money") -> bool:
        self._check(other)
        return self.amount_minor >= other.amount_minor

    def percentage(self, percent: Decimal) -> "Money":
        """Return `percent`% of this amount, rounded half-up to the minor unit."""
        value = (Decimal(self.amount_minor) * percent / Decimal(100)).quantize(
            Decimal("1"), rounding=ROUND_HALF_UP
        )
        return Money(int(value), self.currency)

    @property
    def is_positive(self) -> bool:
        return self.amount_minor > 0

    def to_decimal_str(self) -> str:
        sign = "-" if self.amount_minor < 0 else ""
        whole, cents = divmod(abs(self.amount_minor), 100)
        return f"{sign}{whole}.{cents:02d}"

    def __str__(self) -> str:
        return f"{self.to_decimal_str()} {self.currency}"
