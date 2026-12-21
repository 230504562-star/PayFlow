"""Application service: the use cases of PayFlow.

Use cases: authorize, capture, void, refund, get, history.
The service coordinates domain objects, strategies, the token vault and
the repository. It holds no business rules of the lifecycle itself —
those live in the State objects of the domain layer.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Callable, List, Optional

from ..domain.exceptions import TransactionNotFoundError, ValidationError
from ..domain.money import Money
from ..domain.states import TransactionStatus
from ..domain.transaction import CardInfo, Transaction
from ..security.tokenization import TokenVault, luhn_is_valid, normalize_pan
from .card_networks import CardNetworkResolver
from .ports import TransactionRepository


@dataclass(frozen=True)
class AuthorizeRequest:
    card_number: str
    exp_month: int
    exp_year: int
    cvv: str
    amount: str
    currency: str
    merchant_id: str


class PaymentService:
    def __init__(self, repository: TransactionRepository, vault: TokenVault,
                 resolver: CardNetworkResolver,
                 clock: Callable[[], datetime] = datetime.now) -> None:
        self._repo = repository
        self._vault = vault
        self._resolver = resolver
        self._clock = clock

    # ---- use cases -------------------------------------------------------
    def authorize(self, req: AuthorizeRequest) -> Transaction:
        """Validate the card, ask the issuer, and record the result.

        Invalid input raises ValidationError (nothing is saved).
        A valid request that the issuer rejects is saved as DECLINED.
        """
        pan = normalize_pan(req.card_number)
        if not pan.isdigit():
            raise ValidationError("Card number must contain only digits")
        if not luhn_is_valid(pan):
            raise ValidationError("Invalid card number (Luhn check failed)")

        network = self._resolver.resolve(pan)
        if not network.has_valid_length(pan):
            raise ValidationError(f"Invalid card number length for {network.name}")

        exp_month, exp_year = self._validate_expiry(req.exp_month, req.exp_year)
        cvv = str(req.cvv).strip()
        if not cvv.isdigit() or len(cvv) != network.cvv_length:
            raise ValidationError(f"{network.name} CVV must be {network.cvv_length} digits")

        if not str(req.merchant_id).strip():
            raise ValidationError("merchant_id is required")

        amount = Money.of(req.amount, req.currency)
        if not amount.is_positive:
            raise ValidationError("Amount must be greater than zero")

        card = CardInfo(
            token=self._vault.tokenize(pan),
            brand=network.name,
            last4=pan[-4:],
            exp_month=exp_month,
            exp_year=exp_year,
        )
        # From here on only `card` (token, last4) is used; PAN/CVV are dropped.
        result = network.authorize(pan, amount)
        del pan, cvv

        if result.approved:
            tx = Transaction.authorized(card, amount, network.calculate_fee(amount),
                                        req.merchant_id.strip(), self._clock)
        else:
            tx = Transaction.declined(card, amount, req.merchant_id.strip(),
                                      result.reason, self._clock)
        self._repo.save(tx)
        return tx

    def capture(self, tx_id: str) -> Transaction:
        tx = self.get(tx_id)
        tx.capture()
        self._repo.save(tx)
        return tx

    def void(self, tx_id: str) -> Transaction:
        tx = self.get(tx_id)
        tx.void()
        self._repo.save(tx)
        return tx

    def refund(self, tx_id: str, amount: Optional[str] = None) -> Transaction:
        tx = self.get(tx_id)
        money = Money.of(amount, tx.amount.currency) if amount not in (None, "") else None
        tx.refund(money)
        self._repo.save(tx)
        return tx

    def get(self, tx_id: str) -> Transaction:
        tx = self._repo.get(tx_id)
        if tx is None:
            raise TransactionNotFoundError(f"Transaction '{tx_id}' not found")
        tx._clock = self._clock
        return tx

    def history(self, card_token: Optional[str] = None,
                status: Optional[str] = None,
                merchant_id: Optional[str] = None) -> List[Transaction]:
        status_enum = None
        if status:
            try:
                status_enum = TransactionStatus(status.upper())
            except ValueError:
                raise ValidationError(f"Unknown status '{status}'")
        return self._repo.find(card_token=card_token, status=status_enum,
                               merchant_id=merchant_id)

    # ---- helpers ---------------------------------------------------------
    def _validate_expiry(self, month, year) -> tuple:
        try:
            month, year = int(month), int(year)
        except (TypeError, ValueError):
            raise ValidationError("Expiry month/year must be numbers")
        if year < 100:
            year += 2000
        if not 1 <= month <= 12:
            raise ValidationError("Expiry month must be between 1 and 12")
        now = self._clock()
        if (year, month) < (now.year, now.month):
            raise ValidationError("Card is expired")
        return month, year
