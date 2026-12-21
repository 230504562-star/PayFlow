"""Core domain entities: CardInfo, TransactionEvent and Transaction."""
from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import datetime
from typing import Callable, List, Optional

from .money import Money
from .states import (
    AuthorizedState,
    DeclinedState,
    TransactionState,
    TransactionStatus,
)


@dataclass(frozen=True)
class CardInfo:
    """Safe card data. The full card number (PAN) and CVV are NEVER stored here."""

    token: str
    brand: str
    last4: str
    exp_month: int
    exp_year: int

    @property
    def masked(self) -> str:
        return f"**** **** **** {self.last4}"


@dataclass(frozen=True)
class TransactionEvent:
    """One entry in a transaction's audit trail."""

    type: str  # AUTHORIZE, DECLINE, CAPTURE, VOID, REFUND
    amount: Money
    at: datetime
    note: str = ""


def new_transaction_id() -> str:
    return "txn_" + uuid.uuid4().hex[:12]


@dataclass
class Transaction:
    id: str
    card: CardInfo
    amount: Money
    fee: Money
    merchant_id: str
    created_at: datetime
    refunded_amount: Money
    decline_reason: Optional[str] = None
    events: List[TransactionEvent] = field(default_factory=list)
    _state: TransactionState = field(default_factory=AuthorizedState, repr=False)
    _clock: Callable[[], datetime] = field(default=datetime.now, repr=False, compare=False)

    # ---- factories -------------------------------------------------------
    @classmethod
    def authorized(cls, card: CardInfo, amount: Money, fee: Money, merchant_id: str,
                   clock: Callable[[], datetime]) -> "Transaction":
        now = clock()
        tx = cls(new_transaction_id(), card, amount, fee, merchant_id, now,
                 Money.zero(amount.currency), None, [], AuthorizedState(), clock)
        tx.events.append(TransactionEvent("AUTHORIZE", amount, now))
        return tx

    @classmethod
    def declined(cls, card: CardInfo, amount: Money, merchant_id: str, reason: str,
                 clock: Callable[[], datetime]) -> "Transaction":
        now = clock()
        tx = cls(new_transaction_id(), card, amount, Money.zero(amount.currency),
                 merchant_id, now, Money.zero(amount.currency), reason, [],
                 DeclinedState(), clock)
        tx.events.append(TransactionEvent("DECLINE", amount, now, reason))
        return tx

    # ---- behaviour (delegated to the State object) -----------------------
    def capture(self) -> None:
        self._state.capture(self)

    def void(self) -> None:
        self._state.void(self)

    def refund(self, amount: Optional[Money] = None) -> None:
        """Refund `amount`, or everything that is still refundable if None."""
        self._state.refund(self, amount if amount is not None else self.refundable_amount)

    # ---- queries ---------------------------------------------------------
    @property
    def status(self) -> TransactionStatus:
        return self._state.status

    @property
    def refundable_amount(self) -> Money:
        if self.status in (TransactionStatus.CAPTURED, TransactionStatus.PARTIALLY_REFUNDED):
            return self.amount - self.refunded_amount
        return Money.zero(self.amount.currency)

    # ---- used only by state objects --------------------------------------
    def _change_state(self, new_state: TransactionState, event_type: str, amount: Money) -> None:
        self._state = new_state
        self.events.append(TransactionEvent(event_type, amount, self._clock()))
