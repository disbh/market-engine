from src.engine import Engine


def prompt_int(prompt: str) -> int:
    while True:
        try:
            return int(input(prompt))
        except ValueError:
            print("  Please enter an integer.")


def main():
    engine = Engine()
    print("Market Engine V0.2.0\n")

    while True:
        print("\n─────────────────────────────")
        print("  1. Place order")
        print("  2. Cancel order")
        print("  3. Modify order")
        print("  4. View order book")
        print("  5. View recent orders")
        print("  6. View recent fills")
        print("  7. Exit")
        print("─────────────────────────────")

        choice = prompt_int("Choice: ")

        match choice:
            case 1:
                print("  Format:  BUY|AAPL|100|150  or  SELL|TSLA|50|200")
                order_in = input("  Order: ").strip()
                engine.place_order(order_in)

            case 2:
                oid = prompt_int("  Order ID to cancel: ")
                engine.cancel_order(oid)

            case 3:
                oid = prompt_int("  Order ID to modify: ")
                print("  Leave blank to keep current value.")
                price_in = input("  New price: ").strip()
                qty_in   = input("  New quantity: ").strip()
                new_price = int(price_in) if price_in else None
                new_qty   = int(qty_in)   if qty_in   else None
                engine.modify_order(oid, new_price, new_qty)

            case 4:
                ticker = input("  Ticker: ").strip()
                engine.view_book(ticker)

            case 5:
                engine.view_recent_orders()

            case 6:
                engine.view_fills()

            case 7:
                print("Goodbye.")
                break

            case _:
                print("  Invalid choice.")


if __name__ == "__main__":
    main()
