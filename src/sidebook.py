from src.order import Order


class SideBook:
    """
    Holds all resting orders for one side (bids or asks).

    Bids are sorted descending by price (highest first).
    Asks are sorted ascending by price  (lowest first).
    Within the same price level, orders are FIFO by timestamp.
    """

    def __init__(self, is_bid: bool):
        self.is_bid = is_bid
        self._orders: list[Order] = []

    # ------------------------------------------------------------------
    # Mutations
    # ------------------------------------------------------------------

    def add(self, order: Order) -> None:
        self._orders.append(order)
        self._sort()

    def remove(self, order_id: int) -> Order | None:
        for i, o in enumerate(self._orders):
            if o.order_id == order_id:
                return self._orders.pop(i)
        return None

    # ------------------------------------------------------------------
    # Queries
    # ------------------------------------------------------------------

    def best(self) -> Order | None:
        """Return the best-priced resting order without removing it."""
        return self._orders[0] if self._orders else None

    def pop_best(self) -> Order | None:
        """Remove and return the best-priced resting order."""
        return self._orders.pop(0) if self._orders else None

    def find(self, order_id: int) -> Order | None:
        for o in self._orders:
            if o.order_id == order_id:
                return o
        return None

    def __len__(self) -> int:
        return len(self._orders)

    def __iter__(self):
        return iter(self._orders)

    # ------------------------------------------------------------------
    # Internal
    # ------------------------------------------------------------------

    def _sort(self) -> None:
        # bids: highest price first; asks: lowest price first
        # ties broken by timestamp (earlier = higher priority)
        self._orders.sort(
            key=lambda o: (-o.price if self.is_bid else o.price, o.timestamp)
        )
