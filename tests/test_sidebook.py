from src.order import Order, Side
from src.sidebook import SideBook


def make_order(
    side: Side,
    price: int,
    *,
    quantity: int = 100,
    timestamp: float = 1.0,
) -> Order:
    return Order(
        ticker="AAPL",
        side=side,
        init_quantity=quantity,
        curr_quantity=quantity,
        price=price,
        timestamp=timestamp,
    )


def test_bid_book_prioritizes_highest_price():
    bids = SideBook(is_bid=True)
    low_bid = make_order(Side.BUY, 100)
    high_bid = make_order(Side.BUY, 105)

    bids.add(low_bid)
    bids.add(high_bid)

    assert bids.best() is high_bid


def test_ask_book_prioritizes_lowest_price():
    asks = SideBook(is_bid=False)
    high_ask = make_order(Side.SELL, 105)
    low_ask = make_order(Side.SELL, 100)

    asks.add(high_ask)
    asks.add(low_ask)

    assert asks.best() is low_ask


def test_equal_prices_prioritize_oldest_order():
    bids = SideBook(is_bid=True)
    older = make_order(Side.BUY, 100, timestamp=1.0)
    newer = make_order(Side.BUY, 100, timestamp=2.0)

    bids.add(newer)
    bids.add(older)

    assert list(bids) == [older, newer]


def test_remove_finds_order_by_id():
    bids = SideBook(is_bid=True)
    order = make_order(Side.BUY, 100)
    bids.add(order)

    removed = bids.remove(order.order_id)

    assert removed is order
    assert len(bids) == 0
    assert bids.best() is None


def test_remove_returns_none_for_unknown_id():
    asks = SideBook(is_bid=False)

    assert asks.remove(999_999) is None


def test_pop_best_removes_highest_priority_order():
    asks = SideBook(is_bid=False)
    best = make_order(Side.SELL, 100)
    worse = make_order(Side.SELL, 105)
    asks.add(worse)
    asks.add(best)

    removed = asks.pop_best()

    assert removed is best
    assert asks.best() is worse
