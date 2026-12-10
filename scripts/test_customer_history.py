
from src.data.olist_data import DATA, get_customer_history


# Find customers who have placed multiple orders
customer_counts = DATA["customers"][
    "customer_unique_id"
].value_counts()

repeat_customers = customer_counts[
    customer_counts > 1
]

if repeat_customers.empty:
    print("No repeat customers found.")
else:
    # Select one customer who has multiple customer records
    sample_customer_unique_id = repeat_customers.index[0]

    customer_records = DATA["customers"][
        DATA["customers"]["customer_unique_id"]
        == sample_customer_unique_id
    ]

    # Get one customer_id to find a starting order
    sample_customer_id = customer_records.iloc[0]["customer_id"]

    sample_order = DATA["orders"][
        DATA["orders"]["customer_id"]
        == sample_customer_id
    ].iloc[0]

    sample_order_id = sample_order["order_id"]

    print("\nStarting order ID:")
    print(sample_order_id)

    print("\nCustomer history:")
    history = get_customer_history(sample_order_id)

    print(history)


# Test an invalid order ID
print("\nTesting invalid order ID:")
print(get_customer_history("invalid_order_id"))
