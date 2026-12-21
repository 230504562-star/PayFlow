"""Repository implementations.

* InMemoryTransactionRepository — fast, used by tests and the demo.
* JsonFileTransactionRepository — keeps data between runs in a JSON file.

Both implement the same TransactionRepository interface, so the
PaymentService works with either one without any change.
"""
from __future__ import annotations

import copy
import json
import os
import tempfile
from typing import Dict, List, Optional

from ..application.ports import TransactionRepository
from ..domain.transaction import Transaction
from .mapper import transaction_from_dict, transaction_to_dict


class InMemoryTransactionRepository(TransactionRepository):
    def __init__(self) -> None:
        self._items: Dict[str, Transaction] = {}

    def save(self, tx: Transaction) -> None:
        self._items[tx.id] = copy.deepcopy(tx)

    def get(self, tx_id: str) -> Optional[Transaction]:
        tx = self._items.get(tx_id)
        return copy.deepcopy(tx) if tx else None

    def list_all(self) -> List[Transaction]:
        items = sorted(self._items.values(), key=lambda t: t.created_at, reverse=True)
        return [copy.deepcopy(t) for t in items]


class JsonFileTransactionRepository(TransactionRepository):
    def __init__(self, path: str) -> None:
        self._path = path
        folder = os.path.dirname(os.path.abspath(path))
        os.makedirs(folder, exist_ok=True)
        if not os.path.exists(path):
            self._write({})

    def _read(self) -> Dict[str, dict]:
        with open(self._path, "r", encoding="utf-8") as f:
            return json.load(f)

    def _write(self, data: Dict[str, dict]) -> None:
        # Write to a temp file then rename: the file is never half-written.
        folder = os.path.dirname(os.path.abspath(self._path))
        fd, tmp = tempfile.mkstemp(dir=folder, suffix=".tmp")
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)
        os.replace(tmp, self._path)

    def save(self, tx: Transaction) -> None:
        data = self._read()
        data[tx.id] = transaction_to_dict(tx)
        self._write(data)

    def get(self, tx_id: str) -> Optional[Transaction]:
        d = self._read().get(tx_id)
        return transaction_from_dict(d) if d else None

    def list_all(self) -> List[Transaction]:
        txs = [transaction_from_dict(d) for d in self._read().values()]
        return sorted(txs, key=lambda t: t.created_at, reverse=True)
