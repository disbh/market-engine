from dataclasses import dataclass
from src.order import Order, Side
from src.sidebook import SideBook


@dataclass
class Fill:
    buy_order_id: int
    sell_order_id: int
    ticker: str
    quantity: int
    price: int

    # Returns a human-readable trade description
    def __str__(self):
        return (
            f"FILL  {self.ticker}  qty={self.quantity}  price={self.price}"
            f"  (buy#{self.buy_order_id} x sell#{self.sell_order_id})"
        )


class Book:
    """
    Central limit order book for a single ticker.
    Supports price-time priority matching.
    """

    def __init__(self, ticker: str):
        self.ticker = ticker
        self.bids = SideBook(is_bid=True)
        self.asks = SideBook(is_bid=False)

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def add(self, order: Order) -> list[Fill]:
        """
        Add an order and immediately attempt to match it.
        Returns a (possibly empty) list of fills produced.
        """
        fills: list[Fill] = []

        if order.is_buy():
            fills = self._match(order, self.asks)
            if order.curr_quantity > 0:          # residual rests on the book
                self.bids.add(order)
        else:
            fills = self._match(order, self.bids)
            if order.curr_quantity > 0:
                self.asks.add(order)

        return fills

    def cancel(self, order_id: int) -> Order | None:
        """Remove a resting order by ID. Returns the order or None."""
        removed = self.bids.remove(order_id)
        if removed is None:
            removed = self.asks.remove(order_id)
        return removed

    def modify(self, order_id: int, new_price: int | None = None,
               new_quantity: int | None = None) -> Order | None:
        """
        Modify price or quantity of a resting order.
        Changing price re-queues the order (loses time priority).
        Returns the modified order or None if not found.
        """
        order = self.bids.find(order_id) or self.asks.find(order_id)
        if order is None:
            return None

        if new_quantity is not None:
            order.curr_quantity = new_quantity
        if new_price is not None:
            # cancel + re-add to reset time priority
            self.cancel(order_id)
            order.price = new_price
            import time
            order.timestamp = time.time()
            self.add(order)

        return order

    # ------------------------------------------------------------------
    # Display helpers
    # ------------------------------------------------------------------

    def display(self, depth: int = 5) -> str:
        lines = [f"{'─'*40}", f"  Order Book: {self.ticker}", f"{'─'*40}"]

        asks_slice = list(self.asks)[:depth]
        for o in reversed(asks_slice):
            lines.append(
                f"  ASK  {o.curr_quantity:>6}  @  {o.price:>8}  (#{o.order_id})"
            )

        lines.append(f"  {'─'*34}")

        bids_slice = list(self.bids)[:depth]
        for o in bids_slice:
            lines.append(
                f"  BID  {o.curr_quantity:>6}  @  {o.price:>8}  (#{o.order_id})"
            )

        lines.append(f"{'─'*40}")
        return "\n".join(lines)

    # ------------------------------------------------------------------
    # Internal matching
    # ------------------------------------------------------------------

    def _match(self, incoming: Order, opposite: SideBook) -> list[Fill]:
        fills: list[Fill] = []

        while incoming.curr_quantity > 0:
            best = opposite.best()
            if best is None:
                break

            # Price check: buy must be >= ask; sell must be <= bid
            if incoming.is_buy() and incoming.price < best.price:
                break
            if not incoming.is_buy() and incoming.price > best.price:
                break

            trade_qty = min(incoming.curr_quantity, best.curr_quantity)
            trade_price = best.price          # resting order sets the price

            fill = Fill(
                buy_order_id  = incoming.order_id if incoming.is_buy() else best.order_id,
                sell_order_id = best.order_id     if incoming.is_buy() else incoming.order_id,
                ticker        = self.ticker,
                quantity      = trade_qty,
                price         = trade_price,
            )
            fills.append(fill)

            incoming.curr_quantity -= trade_qty
            best.curr_quantity     -= trade_qty

            if best.curr_quantity == 0:
                opposite.pop_best()

        return fills
