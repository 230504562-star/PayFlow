"""Scripted demo that walks through every feature — good for the presentation."""
from __future__ import annotations

from ..application.payment_service import AuthorizeRequest, PaymentService
from ..domain.exceptions import PayFlowError
from .cli import format_table, format_tx


def _req(card: str, cvv: str, amount: str, currency: str = "USD",
         merchant: str = "cafe_istanbul") -> AuthorizeRequest:
    return AuthorizeRequest(card, 12, 2030, cvv, amount, currency, merchant)


def _step(title: str) -> None:
    print("\n" + "=" * 60 + f"\n {title}\n" + "=" * 60)


def run_demo(service: PaymentService) -> None:
    _step("1) Authorize 100.00 USD on a VISA card")
    tx1 = service.authorize(_req("4111 1111 1111 1111", "123", "100.00"))
    print(format_tx(tx1))

    _step("2) Capture it, then refund 30.00 (partial refund)")
    service.capture(tx1.id)
    print(format_tx(service.refund(tx1.id, "30.00")))

    _step("3) Refund the rest (full refund)")
    print(format_tx(service.refund(tx1.id)))

    _step("4) Authorize 250.00 EUR on a MASTERCARD, then VOID it")
    tx2 = service.authorize(_req("5555555555554444", "123", "250.00", "EUR"))
    print(format_tx(service.void(tx2.id)))

    _step("5) AMEX payment in TRY (3% fee, 4-digit CVV)")
    tx3 = service.authorize(_req("378282246310005", "1234", "1500.00", "TRY"))
    print(format_tx(service.capture(tx3.id)))

    _step("6) Card declined by the issuer")
    print(format_tx(service.authorize(_req("4000000000000002", "123", "20.00"))))

    _step("7) Business rules enforced by the State pattern")
    for label, action in [
        ("Void a CAPTURED payment", lambda: service.void(tx3.id)),
        ("Refund more than captured", lambda: service.refund(tx3.id, "9999.00")),
        ("Capture a VOIDED payment", lambda: service.capture(tx2.id)),
    ]:
        try:
            action()
        except PayFlowError as err:
            print(f"  {label:<28} -> rejected: {err}")

    _step("8) Input validation")
    for label, req in [
        ("Bad card number (Luhn)", _req("4111111111111112", "123", "10")),
        ("Wrong CVV length (AMEX)", _req("378282246310005", "123", "10")),
        ("Negative amount", _req("4111111111111111", "123", "-5")),
        ("Unsupported currency", _req("4111111111111111", "123", "10", "GBP")),
    ]:
        try:
            service.authorize(req)
        except PayFlowError as err:
            print(f"  {label:<28} -> rejected: {err}")

    _step("9) Transaction history (newest first)")
    print(format_table(service.history()))

    _step("10) History of one card (search by token — no card number needed)")
    print(format_table(service.history(card_token=tx1.card.token)))
