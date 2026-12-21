from datetime import datetime

from payflow.application.card_networks import default_resolver
from payflow.application.payment_service import AuthorizeRequest, PaymentService
from payflow.infrastructure.repositories import InMemoryTransactionRepository
from payflow.security.tokenization import TokenVault

FIXED_NOW = datetime(2026, 12, 13, 12, 0, 0)

VISA = "4111111111111111"
MASTERCARD = "5555555555554444"
AMEX = "378282246310005"
DECLINED = "4000000000000002"


def make_service(repo=None) -> PaymentService:
    return PaymentService(repo or InMemoryTransactionRepository(),
                          TokenVault(b"test-key"), default_resolver(),
                          clock=lambda: FIXED_NOW)


def req(card=VISA, cvv="123", amount="100.00", currency="USD",
        month=12, year=2030, merchant="m1") -> AuthorizeRequest:
    return AuthorizeRequest(card, month, year, cvv, amount, currency, merchant)
