"""Domain-level exceptions.

All business-rule violations raise a subclass of PayFlowError so the
presentation layer can map them to user-friendly messages / HTTP codes.
"""


class PayFlowError(Exception):
    """Base class for every PayFlow error."""


class ValidationError(PayFlowError):
    """Input data is invalid (bad card number, expired card, bad amount...)."""


class UnsupportedCardError(ValidationError):
    """No card network strategy matches the given card number."""


class InvalidTransitionError(PayFlowError):
    """An operation is not allowed in the transaction's current state."""


class RefundLimitExceededError(PayFlowError):
    """Refund amount is larger than the remaining refundable amount."""


class TransactionNotFoundError(PayFlowError):
    """No transaction exists with the given id."""
