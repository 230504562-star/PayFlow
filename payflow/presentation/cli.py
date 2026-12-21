"""Command-line interface (interactive menu) for PayFlow."""
from __future__ import annotations

from typing import List

from ..application.payment_service import AuthorizeRequest, PaymentService
from ..domain.exceptions import PayFlowError
from ..domain.transaction import Transaction

TEST_CARDS = """
  Test cards (any future expiry date):
    VISA        4111 1111 1111 1111   CVV 123   -> approved
    MASTERCARD  5555 5555 5555 4444   CVV 123   -> approved
    AMEX        3782 822463 10005     CVV 1234  -> approved
    VISA        4000 0000 0000 0002   CVV 123   -> declined by issuer
    VISA        4000 0000 0000 9995   CVV 123   -> insufficient funds
"""

MENU = """
========== PayFlow ==========
 1) Authorize a payment
 2) Capture a payment
 3) Void a payment
 4) Refund a payment
 5) Show a transaction
 6) Transaction history
 7) Show test cards
 0) Exit
=============================="""


def format_tx(tx: Transaction) -> str:
    lines = [
        f"  ID          : {tx.id}",
        f"  Status      : {tx.status.value}",
        f"  Card        : {tx.card.brand} {tx.card.masked} (exp {tx.card.exp_month:02d}/{tx.card.exp_year})",
        f"  Card token  : {tx.card.token}",
        f"  Amount      : {tx.amount}",
        f"  Fee         : {tx.fee}",
        f"  Refunded    : {tx.refunded_amount}",
        f"  Refundable  : {tx.refundable_amount}",
        f"  Merchant    : {tx.merchant_id}",
        f"  Created     : {tx.created_at:%Y-%m-%d %H:%M:%S}",
    ]
    if tx.decline_reason:
        lines.append(f"  Declined    : {tx.decline_reason}")
    lines.append("  Events      :")
    for e in tx.events:
        note = f" ({e.note})" if e.note else ""
        lines.append(f"     - {e.at:%H:%M:%S} {e.type:<9} {e.amount}{note}")
    return "\n".join(lines)


def format_table(txs: List[Transaction]) -> str:
    if not txs:
        return "  (no transactions)"
    header = f"  {'ID':<17}{'STATUS':<20}{'BRAND':<12}{'CARD':<8}{'AMOUNT':>14}  MERCHANT"
    rows = [header, "  " + "-" * (len(header) + 6)]
    for t in txs:
        rows.append(
            f"  {t.id:<17}{t.status.value:<20}{t.card.brand:<12}{t.card.last4:<8}"
            f"{str(t.amount):>14}  {t.merchant_id}"
        )
    return "\n".join(rows)


def run_cli(service: PaymentService) -> None:
    print("Welcome to PayFlow — card payment processing system")
    while True:
        print(MENU)
        choice = input("Choose: ").strip()
        try:
            if choice == "1":
                req = AuthorizeRequest(
                    card_number=input("Card number: "),
                    exp_month=input("Expiry month (MM): "),
                    exp_year=input("Expiry year (YYYY): "),
                    cvv=input("CVV: "),
                    amount=input("Amount (e.g. 25.50): "),
                    currency=(input("Currency [USD/EUR/TRY] (default USD): ") or "USD"),
                    merchant_id=(input("Merchant ID (default merchant_001): ") or "merchant_001"),
                )
                tx = service.authorize(req)
                print("\nResult:\n" + format_tx(tx))
            elif choice == "2":
                print(format_tx(service.capture(input("Transaction ID: ").strip())))
            elif choice == "3":
                print(format_tx(service.void(input("Transaction ID: ").strip())))
            elif choice == "4":
                tx_id = input("Transaction ID: ").strip()
                amount = input("Refund amount (empty = full refund): ").strip()
                print(format_tx(service.refund(tx_id, amount or None)))
            elif choice == "5":
                print(format_tx(service.get(input("Transaction ID: ").strip())))
            elif choice == "6":
                status = input("Filter by status (empty = all): ").strip() or None
                token = input("Filter by card token (empty = all): ").strip() or None
                print(format_table(service.history(card_token=token, status=status)))
            elif choice == "7":
                print(TEST_CARDS)
            elif choice == "0":
                print("Goodbye!")
                return
            else:
                print("Invalid choice.")
        except PayFlowError as err:
            print(f"\n[ERROR] {err}")
        except (KeyboardInterrupt, EOFError):
            print("\nGoodbye!")
            return
