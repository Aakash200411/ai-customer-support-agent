
from pathlib import Path
import pandas as pd


# --------------------------------------------------
# 1. Find the Olist data folder
# --------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = PROJECT_ROOT / "data" / "raw" / "olist"


# --------------------------------------------------
# 2. Load the CSV files
# --------------------------------------------------

def load_olist_data():
    """
    Load the required Olist tables into pandas DataFrames.

    Returns:
        A dictionary containing the loaded tables.
    """

    files = {
        "orders": "olist_orders_dataset.csv",
        "customers": "olist_customers_dataset.csv",
        "items": "olist_order_items_dataset.csv",
        "payments": "olist_order_payments_dataset.csv",
        "reviews": "olist_order_reviews_dataset.csv",
        "products": "olist_products_dataset.csv",
        "category_translation": "product_category_name_translation.csv",
    }

    data = {}

    for table_name, filename in files.items():
        file_path = DATA_DIR / filename

        if not file_path.exists():
            raise FileNotFoundError(
                f"Required dataset not found: {file_path}"
            )

        data[table_name] = pd.read_csv(
            file_path,
            low_memory=False
        )

    return data


# --------------------------------------------------
# 3. Load the data once
# --------------------------------------------------

DATA = load_olist_data()


# --------------------------------------------------
# 4. Get details of one order
# --------------------------------------------------

def get_order_details(order_id: str):
    """
    Retrieve order, customer, item, payment, and review details.

    Args:
        order_id: The Olist order ID.

    Returns:
        A dictionary containing the order information,
        or None if the order does not exist.
    """

    # Clean the order ID provided by the caller
    order_id = str(order_id).strip()

    if not order_id:
        return None

    orders = DATA["orders"]
    customers = DATA["customers"]
    items = DATA["items"]
    payments = DATA["payments"]
    reviews = DATA["reviews"]
    products = DATA["products"]
    translations = DATA["category_translation"]

    # Find the requested order
    order_matches = orders[
        orders["order_id"] == order_id
    ]

    if order_matches.empty:
        return None

    order = order_matches.iloc[0]

    # Find the customer associated with this order
    customer_matches = customers[
        customers["customer_id"] == order["customer_id"]
    ]

    customer_info = None

    if not customer_matches.empty:
        customer = customer_matches.iloc[0]

        customer_info = {
            "customer_unique_id": customer["customer_unique_id"],
            "city": customer["customer_city"],
            "state": customer["customer_state"],
        }

    # Find all items belonging to this order
    order_items = items[
        items["order_id"] == order_id
    ].copy()

    # Add product category information
    order_items = order_items.merge(
        products[["product_id", "product_category_name"]],
        on="product_id",
        how="left"
    )

    # Translate product categories into English
    order_items = order_items.merge(
        translations,
        on="product_category_name",
        how="left"
    )

    item_records = []

    for _, item in order_items.iterrows():
        category = item["product_category_name_english"]

        if pd.isna(category):
            category = item["product_category_name"]

        if pd.isna(category):
            category = "Unknown"

        item_records.append({
            "product_id": item["product_id"],
            "category": category,
            "quantity": 1,
            "price": float(item["price"]),
            "freight_value": float(item["freight_value"]),
        })

    # Find all payment records for this order
    order_payments = payments[
        payments["order_id"] == order_id
    ]

    payment_records = []

    for _, payment in order_payments.iterrows():
        payment_records.append({
            "payment_type": payment["payment_type"],
            "installments": int(payment["payment_installments"]),
            "payment_value": float(payment["payment_value"]),
        })

    # Calculate total payment across all payment records
    total_payment = float(
        order_payments["payment_value"].sum()
    )

    # Find review records
    order_reviews = reviews[
        reviews["order_id"] == order_id
    ]

    review_records = []

    for _, review in order_reviews.iterrows():
        comment = review["review_comment_message"]

        if pd.isna(comment):
            comment = None

        review_records.append({
            "review_score": int(review["review_score"]),
            "review_comment": comment,
        })

    # Return a structured result
    return {
        "order_id": order["order_id"],
        "order_status": order["order_status"],
        "purchase_date": order["order_purchase_timestamp"],
        "estimated_delivery_date": order["order_estimated_delivery_date"],
        "actual_delivery_date": order["order_delivered_customer_date"],
        "customer": customer_info,
        "items": item_records,
        "item_count": len(item_records),
        "payments": payment_records,
        "total_payment": round(total_payment, 2),
        "reviews": review_records,
    }

def check_delivery_status(order_id: str):
    """
    Check the recorded delivery status of an Olist order.

    Returns delivery information or None if the order
    does not exist.
    """

    order_id = str(order_id).strip()

    if not order_id:
        return None

    orders = DATA["orders"]

    matches = orders[
        orders["order_id"] == order_id
    ]

    if matches.empty:
        return None

    order = matches.iloc[0]

    status = order["order_status"]
    estimated_date = order["order_estimated_delivery_date"]
    actual_date = order["order_delivered_customer_date"]

    # Convert dates from strings to datetime values
    estimated = pd.to_datetime(
        estimated_date,
        errors="coerce"
    )

    actual = pd.to_datetime(
        actual_date,
        errors="coerce"
    )

    result = {
        "order_id": order_id,
        "order_status": status,
        "estimated_delivery_date": estimated_date,
        "actual_delivery_date": actual_date,
        "delivery_result": None,
        "days_difference": None,
        "message": None,
    }

    # Case 1: Order was delivered
    if status == "delivered" and pd.notna(actual) and pd.notna(estimated):

        days_difference = (actual.date() - estimated.date()).days

        result["days_difference"] = days_difference

        if days_difference < 0:
            result["delivery_result"] = "early"
            result["message"] = (
                f"The order was delivered "
                f"{abs(days_difference)} days before "
                f"the estimated delivery date."
            )

        elif days_difference == 0:
            result["delivery_result"] = "on_time"
            result["message"] = (
                "The order was delivered on the "
                "estimated delivery date."
            )

        else:
            result["delivery_result"] = "late"
            result["message"] = (
                f"The order was delivered "
                f"{days_difference} days after "
                f"the estimated delivery date."
            )

    # Case 2: Order status says delivered, but date is missing
    elif status == "delivered":
        result["delivery_result"] = "delivered_date_unavailable"
        result["message"] = (
            "The order status is delivered, but the "
            "actual delivery date is unavailable."
        )

    # Case 3: Order was canceled
    elif status == "canceled":
        result["delivery_result"] = "canceled"
        result["message"] = "The order was canceled."

    # Case 4: Order is unavailable
    elif status == "unavailable":
        result["delivery_result"] = "unavailable"
        result["message"] = (
            "The order is marked as unavailable."
        )

    # Case 5: Other statuses
    else:
        result["delivery_result"] = "not_recorded_as_delivered"
        result["message"] = (
            f"The recorded order status is '{status}'. "
            "The dataset does not contain a completed "
            "customer delivery date for this order."
        )

    return result

def get_customer_history(order_id: str):
    """
    Find a customer's previous orders using a verified order ID.

    Returns a summary of the customer's order history.
    Returns None if the order ID does not exist.
    """

    # 1. Clean the order ID
    order_id = str(order_id).strip()

    # 2. Find the starting order
    starting_order = DATA["orders"][
        DATA["orders"]["order_id"] == order_id
    ]

    if starting_order.empty:
        return None

    # 3. Get the customer_id from the starting order
    customer_id = starting_order.iloc[0]["customer_id"]

    # 4. Find the customer's record
    customer = DATA["customers"][
        DATA["customers"]["customer_id"] == customer_id
    ]

    if customer.empty:
        return None

    # 5. Get the customer's unique ID
    customer_unique_id = customer.iloc[0]["customer_unique_id"]

    # 6. Find all customer records belonging to the same person
    customer_records = DATA["customers"][
        DATA["customers"]["customer_unique_id"]
        == customer_unique_id
    ]

    # These customer records may have different customer_id values
    customer_ids = customer_records["customer_id"].tolist()

    # 7. Find all orders placed by these customer records
    customer_orders = DATA["orders"][
        DATA["orders"]["customer_id"].isin(customer_ids)
    ].copy()

    # 8. Convert purchase timestamps to datetime
    customer_orders["order_purchase_timestamp"] = pd.to_datetime(
        customer_orders["order_purchase_timestamp"],
        errors="coerce"
    )

    # 9. Sort orders from newest to oldest
    customer_orders = customer_orders.sort_values(
        "order_purchase_timestamp",
        ascending=False
    )

    # 10. Helper function to safely format dates
    def format_date(value):
        if pd.isna(value):
            return None

        return str(value)

    # 11. Prepare a clean list of order summaries
    order_history = []

    for _, order in customer_orders.iterrows():

        order_history.append({
            "order_id": order["order_id"],
            "status": order["order_status"],
            "purchase_date": format_date(
                order["order_purchase_timestamp"]
            ),
            "estimated_delivery_date": format_date(
                order["order_estimated_delivery_date"]
            ),
            "actual_delivery_date": format_date(
                order["order_delivered_customer_date"]
            )
        })

    # 12. Return the customer history
    return {
        "customer_location": {
            "city": customer.iloc[0]["customer_city"],
            "state": customer.iloc[0]["customer_state"]
        },
        "total_orders": len(order_history),
        "orders": order_history
    }
