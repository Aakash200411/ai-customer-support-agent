
import sqlite3

from src.data.ticket_data import create_ticket, DATABASE_PATH


def test_ticket_creation():
    result = create_ticket(
        description="Test ticket: customer reports a delayed order.",
        category="delivery",
        order_id="TEST-ORDER-1024",
    )

    assert result["success"] is True
    assert result["ticket_id"].startswith("TKT-")
    assert result["status"] == "open"

    with sqlite3.connect(DATABASE_PATH) as connection:
        row = connection.execute(
            """
            SELECT ticket_id, order_id, category, description, status
            FROM support_tickets
            WHERE ticket_id = ?
            """,
            (result["ticket_id"],),
        ).fetchone()

    assert row is not None
    assert row[0] == result["ticket_id"]
    assert row[1] == "TEST-ORDER-1024"
    assert row[2] == "delivery"
    assert row[4] == "open"

    print("Ticket storage test passed!")
    print("Created ticket:", result["ticket_id"])


if __name__ == "__main__":
    test_ticket_creation()
