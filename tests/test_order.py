from src.order import Order, Side


def make_order(side: Side = Side.BUY) -> Order:
    return Order(
        ticker="AAPL",
        side=side,
        init_quantity=100,
        curr_quantity=100,
        price=150,
        timestamp=1.0,
    )


def test_new_order_stores_initial_and_current_quantity():
    order = make_order()

    assert order.init_quantity == 100
    assert order.curr_quantity == 100


def test_is_buy_identifies_buy_order():
    assert make_order(Side.BUY).is_buy() is True
    assert make_order(Side.SELL).is_buy() is False


def test_order_ids_increase():
    first = make_order()
    second = make_order()

    assert second.order_id == first.order_id + 1


def test_repr_shows_current_and_initial_quantity():
    order = make_order()
    order.curr_quantity = 40

    representation = repr(order)

    assert "BUY" in representation
    assert "40/100x" in representation
    assert "AAPL @ 150" in representation
