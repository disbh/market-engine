"""Local web interface. Run with: python3 -m src.web"""
import argparse
from dataclasses import asdict
from http.server import HTTPServer, SimpleHTTPRequestHandler
import json
import os
from urllib.request import Request, urlopen
from pathlib import Path
import re

from src.engine import Engine, MAX_QTY

ROOT = Path(__file__).resolve().parent.parent / "web"


# Public Cloudflare dummy keys: local demonstrations only, not bot protection.
TEST_SITE_KEY = "1x00000000000000000000AA"
TEST_SECRET_KEY = "1x0000000000000000000000000000000AA"


def verify_turnstile(token, secret):
    if not isinstance(token, str) or not token.strip() or len(token) > 2048:
        return False
    request = Request(
        "https://challenges.cloudflare.com/turnstile/v0/siteverify",
        data=json.dumps({"secret": secret, "response": token}).encode(),
        headers={"Content-Type": "application/json"},
    )
    with urlopen(request, timeout=5) as response:
        result = json.load(response)
    return isinstance(result, dict) and result.get("success") is True


class WebEngine(Engine):
    # Web sessions are deliberately isolated from the CLI's log files.
    def _log(self, message):
        pass

    def snapshot(self):
        orders = [{**asdict(o), "side": o.side.value} for o in self._orders.values()]
        return {"orders": orders, "fills": [asdict(f) for f in self._fills]}

    def command(self, body):
        action = body.get("action")
        if action in ("place", "modify"):
            for key in ("quantity", "price"):
                value = body.get(key)
                if type(value) is not int or value <= 0:
                    raise ValueError(f"{key.capitalize()} must be a positive whole number.")
            if body["quantity"] > MAX_QTY:
                raise ValueError(f"Quantity cannot exceed {MAX_QTY:,}.")
        if action == "place":
            ticker = str(body.get("ticker", "")).upper()
            side = body.get("side")
            if not re.fullmatch(r"[A-Z]{1,5}", ticker) or side not in ("BUY", "SELL"):
                raise ValueError("Enter a valid symbol and order side.")
            self.place_order(f"{side}|{ticker}|{body['quantity']}|{body['price']}")
        elif action in ("cancel", "modify"):
            oid = body.get("id")
            if type(oid) is not int:
                raise ValueError("Invalid order ID.")
            order = self._orders.get(oid)
            if not order or not order.curr_quantity:
                raise ValueError("This order is no longer open.")
            if action == "cancel":
                if not self.cancel_order(oid):
                    raise ValueError("This order is no longer open.")
            else:
                # Capture fills when an amended price crosses the book.
                book = self._books[order.ticker]
                book.cancel(oid)
                order.price = body["price"]
                order.curr_quantity = body["quantity"]
                order.init_quantity = body["quantity"]
                import time
                order.timestamp = time.time()
                self._fills.extend(book.add(order))
        else:
            raise ValueError("Unknown action.")
        return self.snapshot()


def handler(engine):
    site_key = os.environ.get("TURNSTILE_SITE_KEY", TEST_SITE_KEY)
    secret_key = os.environ.get("TURNSTILE_SECRET_KEY", TEST_SECRET_KEY)
    if bool(os.environ.get("TURNSTILE_SITE_KEY")) != bool(os.environ.get("TURNSTILE_SECRET_KEY")):
        raise ValueError("Set both TURNSTILE_SITE_KEY and TURNSTILE_SECRET_KEY.")

    class Handler(SimpleHTTPRequestHandler):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, directory=str(ROOT), **kwargs)

        def respond(self, status, data):
            payload = json.dumps(data).encode()
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)

        def do_GET(self):
            if self.path == "/api/state":
                self.respond(200, engine.snapshot())
            elif self.path == "/api/config":
                self.respond(200, {"turnstile_site_key": site_key,
                                   "turnstile_test_mode": site_key == TEST_SITE_KEY})
            else:
                super().do_GET()

        def do_POST(self):
            if self.path != "/api/orders":
                return self.respond(404, {"error": "Not found"})
            # Reject cross-origin browser writes to the local simulator.
            origin = self.headers.get("Origin")
            if origin and origin != f"http://{self.headers.get('Host')}":
                return self.respond(403, {"error": "Origin not allowed"})
            try:
                size = int(self.headers.get("Content-Length", 0))
                if not 0 < size <= 4096:
                    raise ValueError("Invalid request size.")
                body = json.loads(self.rfile.read(size))
                if not isinstance(body, dict):
                    raise ValueError("Expected an object.")
                if body.get("action") == "place":
                    token = body.pop("turnstile_token", None)
                    try:
                        verified = verify_turnstile(token, secret_key)
                    except (OSError, ValueError):
                        return self.respond(503, {"error": "Verification unavailable. Please try again."})
                    if not verified:
                        return self.respond(403, {"error": "Complete the verification and try again."})
                self.respond(200, engine.command(body))
            except (ValueError, TypeError) as error:
                self.respond(400, {"error": str(error)})
    return Handler


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8000)
    args = parser.parse_args()
    server = HTTPServer(("127.0.0.1", args.port), handler(WebEngine()))
    print(f"Market Engine: http://127.0.0.1:{args.port}", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        server.server_close()


if __name__ == "__main__":
    main()
