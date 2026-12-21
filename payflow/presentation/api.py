"""REST API built only with Python's standard library (no install needed).

Endpoints
---------
POST /payments/authorize        body: card_number, exp_month, exp_year, cvv,
                                      amount, currency, merchant_id
POST /payments/{id}/capture
POST /payments/{id}/void
POST /payments/{id}/refund      body (optional): {"amount": "10.00"}
GET  /payments/{id}
GET  /payments?status=CAPTURED&card_token=tok_...&merchant_id=...
GET  /health
GET  /                         web dashboard (static/index.html)
"""
from __future__ import annotations

import json
import os
import re
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any, Dict, Optional, Tuple
from urllib.parse import parse_qs, urlparse

from ..application.payment_service import AuthorizeRequest, PaymentService
from ..domain.exceptions import (
    InvalidTransitionError,
    PayFlowError,
    RefundLimitExceededError,
    TransactionNotFoundError,
    ValidationError,
)
from ..infrastructure.mapper import transaction_to_dict

ACTION_RE = re.compile(r"^/payments/(txn_[a-f0-9]+)/(capture|void|refund)$")
GET_RE = re.compile(r"^/payments/(txn_[a-f0-9]+)$")
INDEX_HTML = os.path.join(os.path.dirname(os.path.abspath(__file__)), "static", "index.html")


def error_status(err: PayFlowError) -> int:
    if isinstance(err, TransactionNotFoundError):
        return 404
    if isinstance(err, (InvalidTransitionError, RefundLimitExceededError)):
        return 409
    if isinstance(err, ValidationError):
        return 400
    return 400


def make_handler(service: PaymentService, log_requests: bool = True):
    class PayFlowHandler(BaseHTTPRequestHandler):
        server_version = "PayFlow/1.0"

        # ---- helpers -----------------------------------------------------
        def _send(self, status: int, body: Any) -> None:
            data = json.dumps(body, indent=2).encode()
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def _body(self) -> Dict[str, Any]:
            length = int(self.headers.get("Content-Length") or 0)
            if length == 0:
                return {}
            try:
                data = json.loads(self.rfile.read(length))
            except json.JSONDecodeError:
                raise ValidationError("Request body must be valid JSON")
            if not isinstance(data, dict):
                raise ValidationError("Request body must be a JSON object")
            return data

        def _handle(self, fn) -> None:
            try:
                status, body = fn()
                self._send(status, body)
            except PayFlowError as err:
                self._send(error_status(err), {"error": type(err).__name__, "message": str(err)})
            except Exception as err:  # never leak internals
                self._send(500, {"error": "InternalError", "message": "Unexpected error"})
                self.log_error("Unhandled error: %s", err)

        def log_message(self, fmt: str, *args) -> None:
            # Request bodies (which contain card numbers) are never logged.
            if log_requests:
                print("[API] " + fmt % args)

        # ---- routes ------------------------------------------------------
        def do_GET(self) -> None:
            if urlparse(self.path).path in ("/", "/index.html"):
                with open(INDEX_HTML, "rb") as f:
                    page = f.read()
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(page)))
                self.end_headers()
                self.wfile.write(page)
                return

            def route() -> Tuple[int, Any]:
                url = urlparse(self.path)
                if url.path == "/health":
                    return 200, {"status": "ok"}
                if url.path == "/payments":
                    q = {k: v[0] for k, v in parse_qs(url.query).items()}
                    txs = service.history(card_token=q.get("card_token"),
                                          status=q.get("status"),
                                          merchant_id=q.get("merchant_id"))
                    return 200, {"count": len(txs), "items": [transaction_to_dict(t) for t in txs]}
                m = GET_RE.match(url.path)
                if m:
                    return 200, transaction_to_dict(service.get(m.group(1)))
                return 404, {"error": "NotFound", "message": "Unknown endpoint"}
            self._handle(route)

        def do_POST(self) -> None:
            def route() -> Tuple[int, Any]:
                path = urlparse(self.path).path
                if path == "/payments/authorize":
                    b = self._body()
                    missing = [k for k in ("card_number", "exp_month", "exp_year", "cvv", "amount")
                               if k not in b]
                    if missing:
                        raise ValidationError("Missing fields: " + ", ".join(missing))
                    tx = service.authorize(AuthorizeRequest(
                        card_number=str(b["card_number"]), exp_month=b["exp_month"],
                        exp_year=b["exp_year"], cvv=str(b["cvv"]), amount=str(b["amount"]),
                        currency=str(b.get("currency", "USD")),
                        merchant_id=str(b.get("merchant_id", "merchant_001")),
                    ))
                    return (201 if tx.decline_reason is None else 402), transaction_to_dict(tx)
                m = ACTION_RE.match(path)
                if m:
                    tx_id, action = m.groups()
                    if action == "capture":
                        tx = service.capture(tx_id)
                    elif action == "void":
                        tx = service.void(tx_id)
                    else:
                        amount: Optional[str] = self._body().get("amount")
                        tx = service.refund(tx_id, str(amount) if amount is not None else None)
                    return 200, transaction_to_dict(tx)
                return 404, {"error": "NotFound", "message": "Unknown endpoint"}
            self._handle(route)

    return PayFlowHandler


def create_server(service: PaymentService, host: str = "127.0.0.1", port: int = 8000,
                  log_requests: bool = True):
    return ThreadingHTTPServer((host, port), make_handler(service, log_requests))


def run_api(service: PaymentService, host: str = "127.0.0.1", port: int = 8000,
            open_browser: bool = False) -> None:
    server = None
    for candidate in range(port, port + 20):  # if the port is busy, try the next one
        try:
            server = create_server(service, host, candidate)
            port = candidate
            break
        except OSError:
            continue
    if server is None:
        raise SystemExit(f"No free port found between {port} and {port + 19}")
    url = f"http://{host}:{port}"
    print(f"PayFlow running on {url}  (Ctrl+C to stop)")
    print(f"  Web dashboard : {url}/")
    print(f"  REST API      : {url}/payments")
    if open_browser:
        import threading
        import webbrowser
        threading.Timer(0.8, lambda: webbrowser.open(url)).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nAPI stopped.")
    finally:
        server.server_close()
