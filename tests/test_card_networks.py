import unittest

from payflow.application.card_networks import (
    AmexStrategy,
    CardNetworkResolver,
    CardNetworkStrategy,
    MastercardStrategy,
    VisaStrategy,
    default_resolver,
)
from payflow.domain import Money, UnsupportedCardError
from tests.helpers import AMEX, MASTERCARD, VISA


class StrategyTests(unittest.TestCase):
    def setUp(self):
        self.resolver = default_resolver()

    def test_resolves_each_network(self):
        self.assertIsInstance(self.resolver.resolve(VISA), VisaStrategy)
        self.assertIsInstance(self.resolver.resolve(MASTERCARD), MastercardStrategy)
        self.assertIsInstance(self.resolver.resolve("2221000000000009"), MastercardStrategy)
        self.assertIsInstance(self.resolver.resolve(AMEX), AmexStrategy)

    def test_unknown_network(self):
        with self.assertRaises(UnsupportedCardError):
            self.resolver.resolve("6011111111111117")  # Discover is not supported

    def test_fees_differ_per_network(self):
        amount = Money.of("100.00", "USD")
        self.assertEqual(VisaStrategy().calculate_fee(amount), Money.of("2.00", "USD"))
        self.assertEqual(MastercardStrategy().calculate_fee(amount), Money.of("2.10", "USD"))
        self.assertEqual(AmexStrategy().calculate_fee(amount), Money.of("3.00", "USD"))

    def test_open_closed_new_network_without_changing_service(self):
        class TroyStrategy(CardNetworkStrategy):
            name = "TROY"

            def matches(self, pan):
                return pan.startswith("9792")

        resolver = CardNetworkResolver([VisaStrategy(), TroyStrategy()])
        self.assertEqual(resolver.resolve("9792000000000001").name, "TROY")

    def test_issuer_limit(self):
        result = VisaStrategy().authorize(VISA, Money.of("10000.01", "USD"))
        self.assertFalse(result.approved)


if __name__ == "__main__":
    unittest.main()
