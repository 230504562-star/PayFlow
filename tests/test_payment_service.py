import unittest

from payflow.domain import (
    InvalidTransitionError,
    Money,
    RefundLimitExceededError,
    TransactionNotFoundError,
    TransactionStatus,
    ValidationError,
)
from tests.helpers import AMEX, DECLINED, MASTERCARD, VISA, make_service, req


class AuthorizeTests(unittest.TestCase):
    def setUp(self):
        self.service = make_service()

    def test_approved_payment(self):
        tx = self.service.authorize(req())
        self.assertEqual(tx.status, TransactionStatus.AUTHORIZED)
        self.assertEqual(tx.card.brand, "VISA")
        self.assertEqual(tx.card.last4, "1111")
        self.assertEqual(tx.fee, Money.of("2.00", "USD"))

    def test_card_number_with_spaces(self):
        tx = self.service.authorize(req(card="4111 1111 1111 1111"))
        self.assertEqual(tx.status, TransactionStatus.AUTHORIZED)

    def test_declined_payment_is_saved(self):
        tx = self.service.authorize(req(card=DECLINED))
        self.assertEqual(tx.status, TransactionStatus.DECLINED)
        self.assertEqual(tx.decline_reason, "Card declined by issuer")
        self.assertEqual(self.service.get(tx.id).status, TransactionStatus.DECLINED)

    def test_over_limit_is_declined(self):
        tx = self.service.authorize(req(amount="50000"))
        self.assertEqual(tx.status, TransactionStatus.DECLINED)

    def test_validation_errors(self):
        bad = [
            req(card="4111111111111112"),            # Luhn
            req(card="41111111111111a1"),            # not digits
            req(card=AMEX, cvv="123"),               # Amex needs 4-digit CVV
            req(cvv="12"),                           # short CVV
            req(month=13),                           # bad month
            req(month=11, year=2026),                # expired (now = Dec 2026)
            req(amount="0"),                         # zero amount
            req(amount="-10"),                       # negative amount
            req(currency="GBP"),                     # unsupported currency
            req(merchant="  "),                      # empty merchant
        ]
        for r in bad:
            with self.subTest(r=r):
                with self.assertRaises(ValidationError):
                    self.service.authorize(r)
        self.assertEqual(self.service.history(), [])  # nothing saved

    def test_card_expiring_this_month_is_valid(self):
        tx = self.service.authorize(req(month=12, year=26))
        self.assertEqual(tx.card.exp_year, 2026)

    def test_pan_and_cvv_are_never_stored(self):
        tx = self.service.authorize(req(cvv="987"))
        text = repr(tx) + repr(tx.card)
        self.assertNotIn(VISA, text)
        self.assertNotIn("987", text)


class LifecycleTests(unittest.TestCase):
    def setUp(self):
        self.service = make_service()
        self.tx = self.service.authorize(req(amount="100.00"))

    def test_capture(self):
        tx = self.service.capture(self.tx.id)
        self.assertEqual(tx.status, TransactionStatus.CAPTURED)
        self.assertEqual(tx.refundable_amount, Money.of("100", "USD"))

    def test_void_before_capture(self):
        self.assertEqual(self.service.void(self.tx.id).status, TransactionStatus.VOIDED)

    def test_cannot_void_after_capture(self):
        self.service.capture(self.tx.id)
        with self.assertRaises(InvalidTransitionError):
            self.service.void(self.tx.id)

    def test_cannot_refund_before_capture(self):
        with self.assertRaises(InvalidTransitionError):
            self.service.refund(self.tx.id, "10")

    def test_partial_then_full_refund(self):
        self.service.capture(self.tx.id)
        tx = self.service.refund(self.tx.id, "40.00")
        self.assertEqual(tx.status, TransactionStatus.PARTIALLY_REFUNDED)
        self.assertEqual(tx.refundable_amount, Money.of("60", "USD"))
        tx = self.service.refund(self.tx.id, "60.00")
        self.assertEqual(tx.status, TransactionStatus.REFUNDED)
        with self.assertRaises(InvalidTransitionError):
            self.service.refund(self.tx.id, "1")

    def test_full_refund_without_amount(self):
        self.service.capture(self.tx.id)
        tx = self.service.refund(self.tx.id)
        self.assertEqual(tx.status, TransactionStatus.REFUNDED)
        self.assertEqual(tx.refunded_amount, Money.of("100", "USD"))

    def test_refund_more_than_captured(self):
        self.service.capture(self.tx.id)
        with self.assertRaises(RefundLimitExceededError):
            self.service.refund(self.tx.id, "100.01")

    def test_refund_zero_or_negative(self):
        self.service.capture(self.tx.id)
        for amount in ("0", "-5"):
            with self.assertRaises(ValidationError):
                self.service.refund(self.tx.id, amount)

    def test_declined_cannot_be_captured(self):
        tx = self.service.authorize(req(card=DECLINED))
        with self.assertRaises(InvalidTransitionError):
            self.service.capture(tx.id)

    def test_voided_is_terminal(self):
        self.service.void(self.tx.id)
        for op in (self.service.capture, self.service.void):
            with self.assertRaises(InvalidTransitionError):
                op(self.tx.id)

    def test_events_audit_trail(self):
        self.service.capture(self.tx.id)
        self.service.refund(self.tx.id, "10")
        types = [e.type for e in self.service.get(self.tx.id).events]
        self.assertEqual(types, ["AUTHORIZE", "CAPTURE", "REFUND"])

    def test_unknown_id(self):
        with self.assertRaises(TransactionNotFoundError):
            self.service.capture("txn_doesnotexist")


class HistoryTests(unittest.TestCase):
    def setUp(self):
        self.service = make_service()
        self.visa1 = self.service.authorize(req(merchant="shop_a"))
        self.visa2 = self.service.authorize(req(amount="5", merchant="shop_b"))
        self.mc = self.service.authorize(req(card=MASTERCARD, merchant="shop_a"))
        self.service.capture(self.visa2.id)

    def test_all(self):
        self.assertEqual(len(self.service.history()), 3)

    def test_by_card_token(self):
        txs = self.service.history(card_token=self.visa1.card.token)
        self.assertEqual({t.id for t in txs}, {self.visa1.id, self.visa2.id})

    def test_by_status_and_merchant(self):
        self.assertEqual([t.id for t in self.service.history(status="captured")], [self.visa2.id])
        self.assertEqual(len(self.service.history(merchant_id="shop_a")), 2)

    def test_bad_status(self):
        with self.assertRaises(ValidationError):
            self.service.history(status="PAID")


if __name__ == "__main__":
    unittest.main()
