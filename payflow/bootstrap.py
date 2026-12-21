"""Composition root: the ONE place where concrete classes are wired together."""
from __future__ import annotations

import os
import secrets

from .application.card_networks import default_resolver
from .application.payment_service import PaymentService
from .infrastructure.repositories import (
    InMemoryTransactionRepository,
    JsonFileTransactionRepository,
)
from .security.tokenization import TokenVault

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(PROJECT_ROOT, "data")


def _load_or_create_key(path: str) -> bytes:
    """Keep the tokenization key between runs so a card keeps the same token."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    if os.path.exists(path):
        with open(path, "rb") as f:
            return f.read()
    key = secrets.token_bytes(32)
    with open(path, "wb") as f:
        f.write(key)
    return key


def build_service(storage: str = "json") -> PaymentService:
    """storage = "json" (saved in data/transactions.json) or "memory"."""
    if storage == "memory":
        return PaymentService(InMemoryTransactionRepository(), TokenVault(), default_resolver())
    repo = JsonFileTransactionRepository(os.path.join(DATA_DIR, "transactions.json"))
    vault = TokenVault(_load_or_create_key(os.path.join(DATA_DIR, "vault.key")))
    return PaymentService(repo, vault, default_resolver())
