import os
from src.order import Order, Side
from src.book import Book, Fill

LOG_PATH  = "data/log.txt"
CURR_PATH = "data/curr.txt"
MAX_QTY   = 10_000


class Engine:
    """
    Manages one Book per ticker and exposes the top-level API.

    Order string format:  BUY|AAPL|100|150
                          SELL|TSLA|50|200
    """

    def __init__(self):
        self._books: dict[str, Book] = {}
        self._orders: dict[int, Order] = {}   # order_id -> Order
        self._fills: list[Fill] = []
        os.makedirs("data", exist_ok=True)

    # ------------------------------------------------------------------
    # Public commands
    # ------------------------------------------------------------------

    def place_order(self, s: str) -> list[Fill] | None:
        order = self._parse(s)
        if order is None:
            return None

        book = self._get_or_create_book(order.ticker)
        fills = book.add(order)

        self._orders[order.order_id] = order
        self._fills.extend(fills)

        self._log(s)
        print(f"  Placed: {order}")

        if fills:
            for f in fills:
                print(f"  {f}")
        else:
            print("  Order resting on book (no immediate match).")

        return fills

    def cancel_order(self, order_id: int) -> bool:
        order = self._orders.get(order_id)
        if order is None:
            print(f"  Order #{order_id} not found.")
            return False

        book = self._books.get(order.ticker)
        removed = book.cancel(order_id) if book else None

        if removed:
            del self._orders[order_id]
            print(f"  Cancelled: {removed}")
            return True

        print(f"  Order #{order_id} could not be cancelled (already filled?).")
        return False

    def modify_order(self, order_id: int,
                     new_price: int | None = None,
                     new_quantity: int | None = None) -> bool:
        order = self._orders.get(order_id)
        if order is None:
            print(f"  Order #{order_id} not found.")
            return False

        book = self._books.get(order.ticker)
        result = book.modify(order_id, new_price, new_quantity) if book else None

        if result:
            print(f"  Modified: {result}")
            return True

        print(f"  Modify failed for order #{order_id}.")
        return False

    def view_book(self, ticker: str, depth: int = 5) -> None:
        ticker = ticker.upper()
        book = self._books.get(ticker)
        if book is None:
            print(f"  No book found for {ticker}.")
            return
        print(book.display(depth))

    def view_recent_orders(self, n: int = 10) -> None:
        recent = list(self._orders.values())[-n:]
        if not recent:
            print("  No orders placed yet.")
            return
        for o in recent:
            print(f"  {o}")

    def view_fills(self, n: int = 10) -> None:
        recent = self._fills[-n:]
        if not recent:
            print("  No fills yet.")
            return
        for f in recent:
            print(f"  {f}")

    # ------------------------------------------------------------------
    # Parsing & validation
    # ------------------------------------------------------------------

    def _parse(self, s: str) -> Order | None:
        """
        Parse 'SIDE|TICKER|QTY|PRICE' into an Order.
        Returns None and prints an error on invalid input.
        """
        parts = s.strip().split("|")

        if len(parts) != 4:
            print("  Error: expected format  BUY|AAPL|100|150")
            return None

        side_str, ticker, qty_str, price_str = parts

        if side_str not in ("BUY", "SELL"):
            print("  Error: side must be BUY or SELL.")
            return None

        if not (1 <= len(ticker) <= 5 and ticker.isalpha()):
            print("  Error: ticker must be 1-5 alphabetic characters.")
            return None

        try:
            qty   = int(qty_str)
            price = int(price_str)
        except ValueError:
            print("  Error: quantity and price must be integers.")
            return None

        if qty <= 0 or qty > MAX_QTY:
            print(f"  Error: quantity must be 1–{MAX_QTY}.")
            return None

        if price <= 0:
            print("  Error: price must be positive.")
            return None

        return Order(
            ticker        = ticker.upper(),
            side          = Side[side_str],
            init_quantity = qty,
            curr_quantity = qty,
            price         = price,
        )

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    def _get_or_create_book(self, ticker: str) -> Book:
        if ticker not in self._books:
            self._books[ticker] = Book(ticker)
        return self._books[ticker]

    def _log(self, s: str) -> None:
        with open(LOG_PATH, "a") as f:
            f.write(s + "\n")
