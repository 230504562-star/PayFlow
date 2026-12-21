"""State pattern for the transaction lifecycle.

Each state object decides which operations are legal. The Transaction
delegates `capture`, `void` and `refund` to its current state, so there
are no big if/else chains on a status field.

    AUTHORIZED --capture--> CAPTURED --refund(part)--> PARTIALLY_REFUNDED
        |                       |                           |
        +--void--> VOIDED       +--refund(full)--> REFUNDED <+
    DECLINED (terminal)

See docs/adr/0003-state-pattern-for-lifecycle.md.
"""
from __future__ import annotations

from abc import ABC
from enum import Enum
from typing import TYPE_CHECKING, Dict

from .exceptions import InvalidTransitionError, RefundLimitExceededError, ValidationError

if TYPE_CHECKING:  # pragma: no cover
    from .money import Money
    from .transaction import Transaction


class TransactionStatus(str, Enum):
    AUTHORIZED = "AUTHORIZED"
    DECLINED = "DECLINED"
    CAPTURED = "CAPTURED"
    VOIDED = "VOIDED"
    PARTIALLY_REFUNDED = "PARTIALLY_REFUNDED"
    REFUNDED = "REFUNDED"


class TransactionState(ABC):
    """Base state: every operation is forbidden unless a subclass allows it."""

    status: TransactionStatus

    def capture(self, tx: "Transaction") -> None:
        self._forbid("capture")

    def void(self, tx: "Transaction") -> None:
        self._forbid("void")

    def refund(self, tx: "Transaction", amount: "Money") -> None:
        self._forbid("refund")

    def _forbid(self, operation: str) -> None:
        raise InvalidTransitionError(
            f"Cannot {operation} a transaction in state {self.status.value}"
        )


class AuthorizedState(TransactionState):
    status = TransactionStatus.AUTHORIZED

    def capture(self, tx: "Transaction") -> None:
        tx._change_state(CapturedState(), "CAPTURE", tx.amount)

    def void(self, tx: "Transaction") -> None:
        tx._change_state(VoidedState(), "VOID", tx.amount)


class CapturedState(TransactionState):
    status = TransactionStatus.CAPTURED

    def refund(self, tx: "Transaction", amount: "Money") -> None:
        if not amount.is_positive:
            raise ValidationError("Refund amount must be greater than zero")
        remaining = tx.refundable_amount
        if amount > remaining:
            raise RefundLimitExceededError(
                f"Refund {amount} exceeds refundable amount {remaining}"
            )
        tx.refunded_amount = tx.refunded_amount + amount
        new_state: TransactionState
        if tx.refunded_amount == tx.amount:
            new_state = RefundedState()
        else:
            new_state = PartiallyRefundedState()
        tx._change_state(new_state, "REFUND", amount)


class PartiallyRefundedState(CapturedState):
    """Same refund rules as CAPTURED; can keep refunding until fully refunded."""

    status = TransactionStatus.PARTIALLY_REFUNDED


class DeclinedState(TransactionState):
    status = TransactionStatus.DECLINED


class VoidedState(TransactionState):
    status = TransactionStatus.VOIDED


class RefundedState(TransactionState):
    status = TransactionStatus.REFUNDED


_STATES: Dict[TransactionStatus, type] = {
    TransactionStatus.AUTHORIZED: AuthorizedState,
    TransactionStatus.DECLINED: DeclinedState,
    TransactionStatus.CAPTURED: CapturedState,
    TransactionStatus.VOIDED: VoidedState,
    TransactionStatus.PARTIALLY_REFUNDED: PartiallyRefundedState,
    TransactionStatus.REFUNDED: RefundedState,
}


def state_for(status: TransactionStatus) -> TransactionState:
    """Rebuild a state object from a stored status (used by repositories)."""
    return _STATES[TransactionStatus(status)]()
