
from pprint import pprint

from src.data.olist_data import (
    DATA,
    check_delivery_status
)


def main():
    orders = DATA["orders"]

    # Find a delivered order
    delivered_orders = orders[
        orders["order_status"] == "delivered"
    ]

    sample_order_id = delivered_orders.iloc[0]["order_id"]

    print("Testing a delivered order:")
    pprint(check_delivery_status(sample_order_id))

    # Find a canceled order
    canceled_orders = orders[
        orders["order_status"] == "canceled"
    ]

    if not canceled_orders.empty:
        canceled_order_id = canceled_orders.iloc[0]["order_id"]

        print("\nTesting a canceled order:")
        pprint(check_delivery_status(canceled_order_id))

    # Test an invalid ID
    print("\nTesting an invalid order ID:")
    pprint(check_delivery_status("invalid-order-id"))


if __name__ == "__main__":
    main()
