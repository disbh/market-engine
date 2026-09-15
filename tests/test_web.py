import unittest
import json
from http.client import HTTPConnection
from http.server import HTTPServer
from threading import Thread
from unittest.mock import patch
from io import BytesIO
from src.web import WebEngine, handler, verify_turnstile


class WebTests(unittest.TestCase):
    def test_place_match_modify_cancel(self):
        engine = WebEngine()
        engine.command(dict(action="place", ticker="AAPL", side="SELL", quantity=10, price=150))
        engine.command(dict(action="place", ticker="AAPL", side="BUY", quantity=4, price=149))
        buy = engine.snapshot()["orders"][-1]["order_id"]
        result = engine.command(dict(action="modify", id=buy, quantity=4, price=150))
        self.assertEqual(result["fills"][0]["quantity"], 4)
        sell = result["orders"][0]
        self.assertEqual(sell["curr_quantity"], 6)
        result = engine.command(dict(action="cancel", id=sell["order_id"]))
        self.assertFalse(any(o["curr_quantity"] for o in result["orders"]))

    def test_invalid_input_does_not_mutate(self):
        engine = WebEngine()
        for quantity in (0, -1, 10001, 1.5, True):
            with self.assertRaises(ValueError):
                engine.command(dict(action="place", ticker="AAPL", side="BUY", quantity=quantity, price=150))
        self.assertEqual(engine.snapshot(), {"orders": [], "fills": []})


class TurnstileTests(unittest.TestCase):
    def setUp(self):
        self.engine = WebEngine()
        self.server = HTTPServer(("127.0.0.1", 0), handler(self.engine))
        self.thread = Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join()

    def post(self, body):
        connection = HTTPConnection(*self.server.server_address)
        connection.request("POST", "/api/orders", json.dumps(body), {"Content-Type": "application/json"})
        response = connection.getresponse()
        result = response.status, json.loads(response.read())
        connection.close()
        return result

    def placement(self, **extra):
        return dict(action="place", ticker="AAPL", side="BUY", quantity=10, price=150, **extra)

    def test_missing_and_malformed_tokens_never_contact_cloudflare(self):
        with patch("src.web.urlopen") as remote:
            for token in (None, "", " ", 123, "x" * 2049):
                status, _ = self.post(self.placement(turnstile_token=token))
                self.assertEqual(status, 403)
            remote.assert_not_called()
        self.assertEqual(self.engine.snapshot(), {"orders": [], "fills": []})

    def test_rejection_and_outage_do_not_mutate(self):
        for result, status in ((False, 403), (OSError("offline"), 503)):
            with patch("src.web.verify_turnstile") as verify:
                if isinstance(result, Exception):
                    verify.side_effect = result
                else:
                    verify.return_value = result
                self.assertEqual(self.post(self.placement(turnstile_token="token"))[0], status)
        self.assertEqual(self.engine.snapshot(), {"orders": [], "fills": []})

    def test_placement_then_modify_cancel_without_verification(self):
        with patch("src.web.verify_turnstile", return_value=True), patch.object(self.engine, "command", wraps=self.engine.command) as command:
            status, data = self.post(self.placement(turnstile_token="token"))
            self.assertEqual(status, 200)
            self.assertNotIn("turnstile_token", command.call_args.args[0])
        oid = data["orders"][0]["order_id"]
        with patch("src.web.verify_turnstile") as verify:
            self.assertEqual(self.post(dict(action="modify", id=oid, quantity=5, price=149))[0], 200)
            self.assertEqual(self.post(dict(action="cancel", id=oid))[0], 200)
            verify.assert_not_called()

    def test_verifier_sends_secret_and_token_and_checks_success(self):
        for payload, expected in ((b'{"success":true}', True), (b'{"success":false}', False), (b'{}', False)):
            with patch("src.web.urlopen", return_value=BytesIO(payload)) as remote:
                self.assertEqual(verify_turnstile("token", "secret"), expected)
                request = remote.call_args.args[0]
                self.assertEqual(json.loads(request.data), {"secret": "secret", "response": "token"})
                self.assertEqual(remote.call_args.kwargs["timeout"], 5)


if __name__ == "__main__":
    unittest.main()
