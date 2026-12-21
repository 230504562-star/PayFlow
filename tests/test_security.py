import unittest

from payflow.security import TokenVault, luhn_is_valid, mask_pan, normalize_pan
from tests.helpers import AMEX, MASTERCARD, VISA


class SecurityTests(unittest.TestCase):
    def test_luhn(self):
        for pan in (VISA, MASTERCARD, AMEX):
            self.assertTrue(luhn_is_valid(pan))
        self.assertFalse(luhn_is_valid("4111111111111112"))
        self.assertFalse(luhn_is_valid("abcd"))

    def test_normalize_and_mask(self):
        self.assertEqual(normalize_pan("4111 1111-1111 1111"), VISA)
        self.assertEqual(mask_pan(VISA), "**** **** **** 1111")

    def test_token_is_stable_and_hides_pan(self):
        vault = TokenVault(b"k")
        token = vault.tokenize(VISA)
        self.assertEqual(token, vault.tokenize(VISA))
        self.assertNotEqual(token, vault.tokenize(MASTERCARD))
        self.assertTrue(token.startswith("tok_"))
        self.assertNotIn(VISA, token)
        self.assertNotIn(VISA[-4:] + VISA[:6], token)

    def test_different_keys_give_different_tokens(self):
        self.assertNotEqual(TokenVault(b"a").tokenize(VISA), TokenVault(b"b").tokenize(VISA))


if __name__ == "__main__":
    unittest.main()
