# Market Engine

A Python limit-order matching engine with a local web workspace.

## Web interface

```sh
python3 -m src.web
```

Open http://127.0.0.1:8000. Use `--port 8001` to select another port.
No frontend build or third-party runtime dependencies are required.

Place buy and sell limit orders, inspect aggregated depth, amend or cancel open
orders, and review matches. Symbols accept 1–5 letters; prices use positive whole
dollars and quantities range from 1 to 10,000 shares.

The web server is a local simulator, bound to loopback. All browser tabs share
one in-memory session. Restarting the server clears it. It does not connect to a
broker or market feed, and web orders do not write to the CLI log files.

## Command line

```sh
python3 -m src.main
```

## Checks

```sh
python3 -m unittest tests.test_web
python3 -m pytest -q
```

The full test suite requires pytest.

## Turnstile on new orders

New order placement requires a Turnstile token verified by the Python HTTP
handler before it calls the engine. Modify and cancel do not require verification.
The matching engine has no Cloudflare dependency.

By default, the local demo uses Cloudflare's public, always-pass test key pair.
The UI labels this test mode: it exercises the integration but provides no real
bot protection. Start as usual with `python3 -m src.web` and open
http://127.0.0.1:8000. Internet access is needed for the widget and verification.

For real verification, create a Turnstile widget, allow the hostname `127.0.0.1`
for local use, and set both environment variables before starting the server:

```sh
export TURNSTILE_SITE_KEY='your-public-site-key'
export TURNSTILE_SECRET_KEY='your-private-secret-key'
python3 -m src.web
```

The public site key is served through `/api/config`; the secret stays on the
server. Do not commit real secrets. Missing, invalid, expired, or reused tokens
reject placement. Verification outages also reject placement; modify/cancel
remain available. The widget resets after each placement attempt.

Tests mock Cloudflare and do not need internet access:

```sh
python3 -m unittest discover -s tests -p 'test_web.py'
```
