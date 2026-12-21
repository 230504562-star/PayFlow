import unittest
from decimal import Decimal

from payflow.domain import Money, ValidationError


class MoneyTests(unittest.TestCase):
    def test_parses_amount_to_minor_units(self):
        self.assertEqual(Money.of("25.50", "USD").amount_minor, 2550)
        self.assertEqual(Money.of("7", "try").currency, "TRY")

    def test_no_floating_point_errors(self):
        total = Money.of("0.10", "USD") + Money.of("0.20", "USD")
        self.assertEqual(total, Money.of("0.30", "USD"))

    def test_rejects_more_than_two_decimals(self):
        with self.assertRaises(ValidationError):
            Money.of("1.005", "USD")

    def test_rejects_invalid_text_and_currency(self):
        with self.assertRaises(ValidationError):
            Money.of("abc", "USD")
        with self.assertRaises(ValidationError):
            Money.of("10", "GBP")

    def test_cannot_mix_currencies(self):
        with self.assertRaises(ValidationError):
            Money.of("1", "USD") + Money.of("1", "EUR")

    def test_percentage_rounds_half_up(self):
        self.assertEqual(Money.of("10.25", "USD").percentage(Decimal("2")).amount_minor, 21)

    def test_str(self):
        self.assertEqual(str(Money.of("1500", "TRY")), "1500.00 TRY")


if __name__ == "__main__":
    unittest.main()
