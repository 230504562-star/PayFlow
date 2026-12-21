"""Strategy pattern: one strategy per card network (Visa, Mastercard, Amex).

Each strategy knows its own rules: which card numbers it owns, valid
lengths, CVV length, processing fee, and how to ask the (simulated)
issuer bank for authorization. The PaymentService only talks to the
abstract CardNetworkStrategy, so a new network (e.g. Troy) can be added
without changing the service. (Open/Closed Principle)

See docs/adr/0002-strategy-pattern-for-card-networks.md.
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from decimal import Decimal
from typing import Iterable, List, Tuple

from ..domain.exceptions import UnsupportedCardError
from ..domain.money import Money

# Test cards that the simulated issuer always declines.
DECLINED_TEST_CARDS = {
    "4000000000000002": "Card declined by issuer",
    "4000000000009995": "Insufficient funds",
    "5105105105105100": "Card reported lost",
}


@dataclass(frozen=True)
class AuthorizationResult:
    approved: bool
    reason: str = ""


class CardNetworkStrategy(ABC):
    name: str = ""
    lengths: Tuple[int, ...] = (16,)
    cvv_length: int = 3
    fee_percent: Decimal = Decimal("0")
    # Simulated per-transaction limit of the issuer (in minor units).
    single_transaction_limit_minor: int = 1_000_000  # 10,000.00

    @abstractmethod
    def matches(self, pan: str) -> bool:
        """Does this card number belong to this network?"""

    def has_valid_length(self, pan: str) -> bool:
        return len(pan) in self.lengths

    def calculate_fee(self, amount: Money) -> Money:
        return amount.percentage(self.fee_percent)

    def authorize(self, pan: str, amount: Money) -> AuthorizationResult:
        """Simulated call to the issuing bank."""
        if pan in DECLINED_TEST_CARDS:
            return AuthorizationResult(False, DECLINED_TEST_CARDS[pan])
        if amount.amount_minor > self.single_transaction_limit_minor:
            return AuthorizationResult(False, "Amount exceeds card limit")
        return AuthorizationResult(True)


class VisaStrategy(CardNetworkStrategy):
    name = "VISA"
    lengths = (13, 16, 19)
    fee_percent = Decimal("2.0")

    def matches(self, pan: str) -> bool:
        return pan.startswith("4")


class MastercardStrategy(CardNetworkStrategy):
    name = "MASTERCARD"
    lengths = (16,)
    fee_percent = Decimal("2.1")

    def matches(self, pan: str) -> bool:
        if len(pan) < 4 or not pan[:4].isdigit():
            return False
        first2, first4 = int(pan[:2]), int(pan[:4])
        return 51 <= first2 <= 55 or 2221 <= first4 <= 2720


class AmexStrategy(CardNetworkStrategy):
    name = "AMEX"
    lengths = (15,)
    cvv_length = 4
    fee_percent = Decimal("3.0")
    single_transaction_limit_minor = 2_000_000  # 20,000.00

    def matches(self, pan: str) -> bool:
        return pan.startswith(("34", "37"))


class CardNetworkResolver:
    """Picks the right strategy for a card number."""

    def __init__(self, strategies: Iterable[CardNetworkStrategy]) -> None:
        self._strategies: List[CardNetworkStrategy] = list(strategies)

    def resolve(self, pan: str) -> CardNetworkStrategy:
        for strategy in self._strategies:
            if strategy.matches(pan):
                return strategy
        raise UnsupportedCardError("Card network is not supported")


def default_resolver() -> CardNetworkResolver:
    return CardNetworkResolver([VisaStrategy(), MastercardStrategy(), AmexStrategy()])
