"""Converts Transaction objects to/from plain dictionaries (JSON)."""
from __future__ import annotations

from datetime import datetime
from typing import Any, Dict

from ..domain.money import Money
from ..domain.states import TransactionStatus, state_for
from ..domain.transaction import CardInfo, Transaction, TransactionEvent


def _money(m: Money) -> Dict[str, Any]:
    return {"amount": m.to_decimal_str(), "amount_minor": m.amount_minor, "currency": m.currency}


def _money_from(d: Dict[str, Any]) -> Money:
    return Money(int(d["amount_minor"]), d["currency"])


def transaction_to_dict(tx: Transaction) -> Dict[str, Any]:
    return {
        "id": tx.id,
        "status": tx.status.value,
        "card": {
            "token": tx.card.token,
            "brand": tx.card.brand,
            "last4": tx.card.last4,
            "masked": tx.card.masked,
            "exp_month": tx.card.exp_month,
            "exp_year": tx.card.exp_year,
        },
        "amount": _money(tx.amount),
        "fee": _money(tx.fee),
        "refunded_amount": _money(tx.refunded_amount),
        "refundable_amount": _money(tx.refundable_amount),
        "merchant_id": tx.merchant_id,
        "decline_reason": tx.decline_reason,
        "created_at": tx.created_at.isoformat(timespec="seconds"),
        "events": [
            {"type": e.type, "amount": _money(e.amount),
             "at": e.at.isoformat(timespec="seconds"), "note": e.note}
            for e in tx.events
        ],
    }


def transaction_from_dict(d: Dict[str, Any]) -> Transaction:
    c = d["card"]
    card = CardInfo(c["token"], c["brand"], c["last4"], int(c["exp_month"]), int(c["exp_year"]))
    events = [
        TransactionEvent(e["type"], _money_from(e["amount"]),
                         datetime.fromisoformat(e["at"]), e.get("note", ""))
        for e in d.get("events", [])
    ]
    return Transaction(
        id=d["id"],
        card=card,
        amount=_money_from(d["amount"]),
        fee=_money_from(d["fee"]),
        merchant_id=d["merchant_id"],
        created_at=datetime.fromisoformat(d["created_at"]),
        refunded_amount=_money_from(d["refunded_amount"]),
        decline_reason=d.get("decline_reason"),
        events=events,
        _state=state_for(TransactionStatus(d["status"])),
    )
