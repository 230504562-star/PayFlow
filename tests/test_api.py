import json
import threading
import unittest
import urllib.error
import urllib.request

from payflow.presentation.api import create_server
from tests.helpers import DECLINED, make_service


class ApiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = create_server(make_service(), port=0, log_requests=False)  # port 0 = any free port
        cls.base = f"http://127.0.0.1:{cls.server.server_address[1]}"
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()

    def call(self, method, path, body=None):
        data = json.dumps(body).encode() if body is not None else None
        request = urllib.request.Request(self.base + path, data=data, method=method,
                                         headers={"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(request) as resp:
                return resp.status, json.loads(resp.read())
        except urllib.error.HTTPError as err:
            return err.code, json.loads(err.read())

    def authorize(self, card="4111111111111111", amount="50.00"):
        return self.call("POST", "/payments/authorize", {
            "card_number": card, "exp_month": 12, "exp_year": 2030, "cvv": "123",
            "amount": amount, "currency": "USD", "merchant_id": "api_shop"})

    def test_full_flow(self):
        status, tx = self.authorize()
        self.assertEqual(status, 201)
        self.assertEqual(tx["status"], "AUTHORIZED")
        self.assertNotIn("card_number", json.dumps(tx))

        status, tx = self.call("POST", f"/payments/{tx['id']}/capture")
        self.assertEqual((status, tx["status"]), (200, "CAPTURED"))

        status, tx = self.call("POST", f"/payments/{tx['id']}/refund", {"amount": "20.00"})
        self.assertEqual((status, tx["status"]), (200, "PARTIALLY_REFUNDED"))

        status, got = self.call("GET", f"/payments/{tx['id']}")
        self.assertEqual(got["refunded_amount"]["amount"], "20.00")

    def test_error_codes(self):
        _, tx = self.authorize()
        self.call("POST", f"/payments/{tx['id']}/void")
        self.assertEqual(self.call("POST", f"/payments/{tx['id']}/capture")[0], 409)
        self.assertEqual(self.call("GET", "/payments/txn_000000000000")[0], 404)
        self.assertEqual(self.authorize(card="1234")[0], 400)
        self.assertEqual(self.call("POST", "/payments/authorize", {"amount": "1"})[0], 400)
        self.assertEqual(self.authorize(card=DECLINED)[0], 402)

    def test_dashboard_page(self):
        with urllib.request.urlopen(self.base + "/") as resp:
            self.assertEqual(resp.status, 200)
            self.assertIn(b"PayFlow", resp.read())

    def test_history_and_health(self):
        self.authorize()
        status, body = self.call("GET", "/payments?merchant_id=api_shop")
        self.assertEqual(status, 200)
        self.assertGreaterEqual(body["count"], 1)
        self.assertEqual(self.call("GET", "/health"), (200, {"status": "ok"}))


if __name__ == "__main__":
    unittest.main()
