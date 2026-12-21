"""Card tokenization and PAN helpers (PCI DSS awareness).

Rules followed in PayFlow (see docs/adr/0005-tokenization-and-pci-dss.md):
  * The full card number (PAN) is never stored, logged or returned.
  * The CVV is only used during validation and is discarded immediately.
  * Transactions keep only: token, brand, last 4 digits and expiry date.
  * The same card always maps to the same token, so history can be
    searched by card without knowing the card number.
"""
from __future__ import annotations

import hashlib
import hmac
import secrets
from typing import Optional


def normalize_pan(card_number: str) -> str:
    """Remove spaces and dashes: '4111 1111-1111 1111' -> '4111111111111111'."""
    return "".join(ch for ch in str(card_number) if ch not in " -")


def luhn_is_valid(pan: str) -> bool:
    """Luhn (mod 10) checksum used by all card networks."""
    if not pan.isdigit() or len(pan) < 12:
        return False
    total = 0
    for i, ch in enumerate(reversed(pan)):
        digit = int(ch)
        if i % 2 == 1:
            digit *= 2
            if digit > 9:
                digit -= 9
        total += digit
    return total % 10 == 0


def mask_pan(pan: str) -> str:
    return "**** **** **** " + pan[-4:]


class TokenVault:
    """Maps a card to a token.

    The token is an HMAC-SHA256 of the PAN with a secret key, so it is
    one-way: the card number cannot be recovered from the token, and the
    same card always gets the same token. The PAN itself is never kept.
    In a real system this would be an external PCI-certified vault / HSM.
    """

    def __init__(self, secret_key: Optional[bytes] = None) -> None:
        self._key = secret_key or secrets.token_bytes(32)

    def tokenize(self, pan: str) -> str:
        digest = hmac.new(self._key, pan.encode(), hashlib.sha256).hexdigest()
        return "tok_" + digest[:16]
