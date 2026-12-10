
from src.data.ticket_data import (
    create_ticket,
    add_ticket_message,
    get_ticket_messages,
)


def test_ticket_messages():

    # 1. Create a test ticket
    created = create_ticket(
        description="Testing ticket conversation history",
        category="delivery",
        order_id="TEST-MESSAGES-001",
    )

    assert created["success"] is True

    ticket_id = created["ticket_id"]
    print("Ticket created:", ticket_id)

    # 2. Add the first customer message
    first = add_ticket_message(
        ticket_id=ticket_id,
        sender="customer",
        message="My package has not arrived yet.",
    )

    assert first["success"] is True
    print("First message added: PASSED")

    # 3. Add an agent message
    second = add_ticket_message(
        ticket_id=ticket_id,
        sender="agent",
        message="We have recorded your delivery concern.",
    )

    assert second["success"] is True
    print("Second message added: PASSED")

    # 4. Add another customer message
    third = add_ticket_message(
        ticket_id=ticket_id,
        sender="customer",
        message="Can you provide an update?",
    )

    assert third["success"] is True
    print("Third message added: PASSED")

    # 5. Retrieve conversation history
    history = get_ticket_messages(ticket_id)

    assert history["success"] is True
    assert history["count"] == 3

    messages = history["messages"]

    # Verify chronological order
    assert messages[0]["sender"] == "customer"
    assert messages[1]["sender"] == "agent"
    assert messages[2]["sender"] == "customer"

    print("Chronological message retrieval: PASSED")

    # 6. Verify message contents
    assert messages[0]["message"] == "My package has not arrived yet."
    assert messages[1]["message"] == "We have recorded your delivery concern."
    assert messages[2]["message"] == "Can you provide an update?"

    print("Message content verification: PASSED")

    # 7. Reject an invalid sender
    invalid_sender = add_ticket_message(
        ticket_id=ticket_id,
        sender="unknown",
        message="Invalid sender test",
    )

    assert invalid_sender["success"] is False
    print("Invalid sender rejected: PASSED")

    # 8. Reject an empty message
    empty_message = add_ticket_message(
        ticket_id=ticket_id,
        sender="customer",
        message="   ",
    )

    assert empty_message["success"] is False
    print("Empty message rejected: PASSED")

    # 9. Reject a nonexistent ticket
    missing_ticket = add_ticket_message(
        ticket_id="TKT-INVALID123",
        sender="customer",
        message="Test message",
    )

    assert missing_ticket["success"] is False
    print("Nonexistent ticket rejected: PASSED")

    print("\nAll ticket conversation tests passed!")


if __name__ == "__main__":
    test_ticket_messages()
