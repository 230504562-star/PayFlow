"""Interfaces (ports) that the application layer depends on.

The application layer depends on this abstraction, not on a concrete
database. Infrastructure provides the implementations.
(Dependency Inversion Principle — see docs/adr/0004-repository-pattern.md)
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from typing import List, Optional

from ..domain.states import TransactionStatus
from ..domain.transaction import Transaction


class TransactionRepository(ABC):
    @abstractmethod
    def save(self, tx: Transaction) -> None:
        """Insert or update a transaction."""

    @abstractmethod
    def get(self, tx_id: str) -> Optional[Transaction]:
        """Return the transaction or None if it does not exist."""

    @abstractmethod
    def list_all(self) -> List[Transaction]:
        """Return all transactions, newest first."""

    def find(self, card_token: Optional[str] = None,
             status: Optional[TransactionStatus] = None,
             merchant_id: Optional[str] = None) -> List[Transaction]:
        """Filter transactions. Subclasses may override with a faster query."""
        result = self.list_all()
        if card_token:
            result = [t for t in result if t.card.token == card_token]
        if status:
            result = [t for t in result if t.status == status]
        if merchant_id:
            result = [t for t in result if t.merchant_id == merchant_id]
        return result
