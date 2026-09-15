from src.engine import Engine
from src.order import Side


def test_parse_creates_order_with_both_quantities():
    engine = Engine()

    order = engine._parse("BUY|aapl|100|150")

    assert order is not None
    assert order.ticker == "AAPL"
    assert order.side is Side.BUY
    assert order.init_quantity == 100
    assert order.curr_quantity == 100
    assert order.price == 150


def test_parse_rejects_invalid_format(capsys):
    engine = Engine()

    order = engine._parse("BUY,AAPL,100,150")

    assert order is None
    assert "expected format" in capsys.readouterr().out


def test_parse_rejects_invalid_side(capsys):
    engine = Engine()

    order = engine._parse("HOLD|AAPL|100|150")

    assert order is None
    assert "side must be BUY or SELL" in capsys.readouterr().out


def test_parse_rejects_invalid_ticker(capsys):
    engine = Engine()

    order = engine._parse("BUY|AAPL1|100|150")

    assert order is None
    assert "ticker must be" in capsys.readouterr().out


def test_parse_rejects_out_of_range_quantity(capsys):
    engine = Engine()

    order = engine._parse("BUY|AAPL|0|150")

    assert order is None
    assert "quantity must be" in capsys.readouterr().out


def test_parse_rejects_non_positive_price(capsys):
    engine = Engine()

    order = engine._parse("BUY|AAPL|100|0")

    assert order is None
    assert "price must be positive" in capsys.readouterr().out


def test_get_or_create_book_reuses_ticker_book():
    engine = Engine()

    first = engine._get_or_create_book("AAPL")
    second = engine._get_or_create_book("AAPL")

    assert first is second
    assert len(engine._books) == 1


def test_different_tickers_receive_different_books():
    engine = Engine()

    aapl = engine._get_or_create_book("AAPL")
    tsla = engine._get_or_create_book("TSLA")

    assert aapl is not tsla
    assert engine._books == {"AAPL": aapl, "TSLA": tsla}
