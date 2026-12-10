
from pathlib import Path
import pandas as pd

DATA_DIR = Path("data/raw/olist")


def load_csv(filename):
    """Load a CSV file from the Olist data folder."""
    path = DATA_DIR / filename

    if not path.exists():
        raise FileNotFoundError(f"File not found: {path}")

    return pd.read_csv(path, low_memory=False)


def check_unique(df, column, table_name):
    """Check whether a column contains unique values."""
    total = len(df)
    unique = df[column].nunique()
    duplicates = df[column].duplicated().sum()

    print(f"\n{table_name}.{column}")
    print(f"  Total rows: {total:,}")
    print(f"  Unique values: {unique:,}")
    print(f"  Duplicate values: {duplicates:,}")


def check_relationship(
    parent_df,
    child_df,
    parent_key,
    child_key,
    relationship_name
):
    """Check whether child records reference valid parent records."""
    parent_ids = set(parent_df[parent_key].dropna())
    child_ids = set(child_df[child_key].dropna())

    unmatched = child_ids - parent_ids

    print(f"\n{relationship_name}")
    print(f"  IDs in child table: {len(child_ids):,}")
    print(f"  IDs not found in parent: {len(unmatched):,}")

    if unmatched:
        print("  Example unmatched IDs:")
        print(list(unmatched)[:5])


def main():
    print("Loading Olist tables...")

    orders = load_csv("olist_orders_dataset.csv")
    customers = load_csv("olist_customers_dataset.csv")
    items = load_csv("olist_order_items_dataset.csv")
    payments = load_csv("olist_order_payments_dataset.csv")
    reviews = load_csv("olist_order_reviews_dataset.csv")

    print("\n" + "=" * 60)
    print("1. CHECK UNIQUE IDs")
    print("=" * 60)

    check_unique(orders, "order_id", "Orders")
    check_unique(customers, "customer_id", "Customers")
    check_unique(customers, "customer_unique_id", "Customers")
    check_unique(items, "order_id", "Order Items")
    check_unique(payments, "order_id", "Payments")
    check_unique(reviews, "order_id", "Reviews")

    print("\n" + "=" * 60)
    print("2. CHECK TABLE RELATIONSHIPS")
    print("=" * 60)

    check_relationship(
        orders, customers,
        "customer_id", "customer_id",
        "Orders -> Customers"
    )

    check_relationship(
        orders, items,
        "order_id", "order_id",
        "Orders -> Order Items"
    )

    check_relationship(
        orders, payments,
        "order_id", "order_id",
        "Orders -> Payments"
    )

    check_relationship(
        orders, reviews,
        "order_id", "order_id",
        "Orders -> Reviews"
    )

    print("\n" + "=" * 60)
    print("3. ORDER STATUS COUNTS")
    print("=" * 60)

    print(orders["order_status"].value_counts(dropna=False))

    print("\n" + "=" * 60)
    print("4. MISSING DELIVERY DATES")
    print("=" * 60)

    print(
        "Missing customer delivery date:",
        orders["order_delivered_customer_date"].isna().sum()
    )

    print(
        "Missing estimated delivery date:",
        orders["order_estimated_delivery_date"].isna().sum()
    )

    print("\nAnalysis completed.")


if __name__ == "__main__":
    main()
