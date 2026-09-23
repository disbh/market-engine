from dataclasses import dataclass, field
from enum import Enum
import time


class Side(Enum):
    BUY = "BUY"
    SELL = "SELL"


_next_id = 0

def _new_id() -> int:
    global _next_id
    _next_id += 1
    return _next_id


@dataclass
class Order:
    ticker: str
    side: Side
    init_quantity: int
    curr_quantity: int
    price: int
    order_id: int = field(default_factory=_new_id)
    timestamp: float = field(default_factory=time.time)

    def is_buy(self) -> bool:
        return self.side == Side.BUY

    def __repr__(self):
        return (
            f"Order(id={self.order_id}, {self.side.value} "
            f"{self.curr_quantity}/{self.init_quantity}x "
            f"{self.ticker} @ {self.price})"
        )
