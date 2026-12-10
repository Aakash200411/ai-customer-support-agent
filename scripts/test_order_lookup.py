
from pprint import pprint

from src.data.olist_data import DATA, get_order_details


def main():
    # Select an actual order from the dataset
    orders = DATA["orders"]

    # Choose a delivered order so we can inspect a complete example
    delivered_orders = orders[
        orders["order_status"] == "delivered"
    ]

    if delivered_orders.empty:
        print("No delivered orders found.")
        return

    # Use the first delivered order in the dataset
    sample_order_id = delivered_orders.iloc[0]["order_id"]

    print("Testing order lookup...")
    print(f"Sample order ID: {sample_order_id}")

    # Call our function
    result = get_order_details(sample_order_id)

    if result is None:
        print("Order was not found.")
        return

    print("\nOrder details:")
    pprint(result)

    # Test an order ID that should not exist
    print("\nTesting an invalid order ID...")
    invalid_result = get_order_details("invalid-order-id")

    print("Invalid order result:", invalid_result)


if __name__ == "__main__":
    main()
