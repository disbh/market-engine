from src.book import Book
from src.order import Order, Side

# Initialize a sample order

def make_order(
    side: Side,
    quantity: int,
    price: int,
    *,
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


def test_non_crossing_orders_rest_on_opposite_sides():
    book = Book("AAPL")
    sell = make_order(Side.SELL, 50, 105)
    buy = make_order(Side.BUY, 50, 100)

    assert book.add(sell) == []
    assert book.add(buy) == []

    assert book.asks.best() is sell
    assert book.bids.best() is buy


def test_crossing_orders_create_fill_at_resting_price():
    book = Book("AAPL")
    sell = make_order(Side.SELL, 50, 100)
    buy = make_order(Side.BUY, 50, 105)
    book.add(sell)

    fills = book.add(buy)

    assert len(fills) == 1
    fill = fills[0]
    assert fill.buy_order_id == buy.order_id
    assert fill.sell_order_id == sell.order_id
    assert fill.ticker == "AAPL"
    assert fill.quantity == 50
    assert fill.price == 100
    assert buy.curr_quantity == 0
    assert sell.curr_quantity == 0
    assert book.bids.best() is None
    assert book.asks.best() is None


def test_partial_fill_changes_only_current_quantity():
    book = Book("AAPL")
    sell = make_order(Side.SELL, 100, 100)
    buy = make_order(Side.BUY, 40, 105)
    book.add(sell)

    fills = book.add(buy)

    assert [fill.quantity for fill in fills] == [40]
    assert sell.init_quantity == 100
    assert sell.curr_quantity == 60
    assert buy.init_quantity == 40
    assert buy.curr_quantity == 0
    assert book.asks.best() is sell


def test_incoming_order_can_match_multiple_price_levels():
    book = Book("AAPL")
    first_sell = make_order(Side.SELL, 30, 100, timestamp=1.0)
    second_sell = make_order(Side.SELL, 40, 101, timestamp=2.0)
    book.add(first_sell)
    book.add(second_sell)

    buy = make_order(Side.BUY, 60, 101)
    fills = book.add(buy)

    assert [(fill.quantity, fill.price) for fill in fills] == [
        (30, 100),
        (30, 101),
    ]
    assert buy.curr_quantity == 0
    assert second_sell.curr_quantity == 10
    assert book.asks.best() is second_sell


def test_incoming_remainder_rests_on_book():
    book = Book("AAPL")
    sell = make_order(Side.SELL, 25, 100)
    buy = make_order(Side.BUY, 40, 100)
    book.add(sell)

    book.add(buy)

    assert buy.init_quantity == 40
    assert buy.curr_quantity == 15
    assert book.bids.best() is buy
    assert book.asks.best() is None


def test_cancel_removes_resting_order():
    book = Book("AAPL")
    order = make_order(Side.BUY, 50, 100)
    book.add(order)

    removed = book.cancel(order.order_id)

    assert removed is order
    assert book.bids.best() is None


def test_modify_quantity_changes_remaining_not_initial_quantity():
    book = Book("AAPL")
    order = make_order(Side.BUY, 100, 100)
    book.add(order)

    result = book.modify(order.order_id, new_quantity=60)

    assert result is order
    assert order.init_quantity == 100
    assert order.curr_quantity == 60


def test_display_uses_current_quantity():
    book = Book("AAPL")
    order = make_order(Side.BUY, 100, 100)
    order.curr_quantity = 25
    book.add(order)

    display = book.display()

    assert "BID      25" in display
    assert "BID     100" not in display
