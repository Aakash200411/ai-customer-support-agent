import uuid

from src.agent_tools import (
    order_details_tool,
    delivery_status_tool,
    customer_history_tool,
    policy_search_tool,
    create_ticket_tool,
    ticket_lookup_tool,
    ticket_list_tool,
    update_ticket_status_tool,
)

from src.data.ticket_data import (
    create_ticket,
    get_ticket,
    get_tickets_by_order_id,
    update_ticket_status,
    add_ticket_message,
    get_ticket_messages,
)


def test_ticket_lookup_validation():
    # Invalid ticket IDs
    assert get_ticket(None)["success"] is False
    assert get_ticket("")["success"] is False
    assert get_ticket("   ")["success"] is False

    # Create a test ticket
    created = create_ticket(
        description="Test ticket lookup",
        category="delivery",
        order_id="TEST-LOOKUP-001",
    )

    assert created["success"] is True

    ticket_id = created["ticket_id"]

    # Valid lookup
    result = ticket_lookup_tool.invoke(
        {"ticket_id": ticket_id.lower()}
    )

    assert result["success"] is True
    assert result["ticket"]["ticket_id"] == ticket_id

    # Nonexistent ticket
    missing = ticket_lookup_tool.invoke(
        {"ticket_id": "TKT-00000000"}
    )

    assert missing["success"] is False

    print("Ticket lookup validation tests passed!")


def test_ticket_list_validation():
    # Invalid order IDs
    assert get_tickets_by_order_id(None)["success"] is False
    assert get_tickets_by_order_id("")["success"] is False
    assert get_tickets_by_order_id("   ")["success"] is False

    # Create two tickets linked to the same test order
    order_id = f"TEST-TICKET-LIST-{uuid.uuid4().hex}"

    first = create_ticket(
        description="First test ticket",
        category="delivery",
        order_id=order_id,
    )

    second = create_ticket(
        description="Second test ticket",
        category="refund",
        order_id=order_id,
    )

    assert first["success"] is True
    assert second["success"] is True

    # Retrieve tickets through the tool
    result = ticket_list_tool.invoke(
        {"order_id": order_id}
    )

    assert result["success"] is True
    assert len(result["tickets"]) == 2

    # Verify newest-first ordering
    tickets = result["tickets"]
    assert tickets[0]["ticket_id"] == second["ticket_id"]
    assert tickets[1]["ticket_id"] == first["ticket_id"]

    # An order with no tickets should return an empty list
    empty_result = ticket_list_tool.invoke(
        {"order_id": "TEST-ORDER-WITH-NO-TICKETS"}
    )

    assert empty_result["success"] is True
    assert empty_result["tickets"] == []

    print("Ticket listing validation tests passed!")


def test_ticket_status_input_validation():
    # Invalid ticket ID types
    assert update_ticket_status(None, "in_progress")["success"] is False
    assert update_ticket_status(123, "in_progress")["success"] is False

    # Invalid status types
    assert update_ticket_status("TKT-00000000", None)["success"] is False
    assert update_ticket_status("TKT-00000000", 123)["success"] is False

    # Empty values
    assert update_ticket_status("", "in_progress")["success"] is False
    assert update_ticket_status("TKT-00000000", "")["success"] is False
    assert update_ticket_status("TKT-00000000", "   ")["success"] is False

    # Create an isolated ticket
    created = create_ticket(
        description="Status validation test",
        category="delivery",
        order_id="TEST-STATUS-VALIDATION-001",
    )

    assert created["success"] is True
    ticket_id = created["ticket_id"]

    # Invalid status must not change the database
    invalid_result = update_ticket_status(
        ticket_id,
        "pending",
    )

    assert invalid_result["success"] is False

    unchanged_ticket = get_ticket(ticket_id)

    assert unchanged_ticket["success"] is True
    assert unchanged_ticket["ticket"]["status"] == "open"

    # Valid update should still work
    valid_result = update_ticket_status(
        ticket_id,
        "in_progress",
    )

    assert valid_result["success"] is True
    assert valid_result["status"] == "in_progress"

    print("Ticket status input validation tests passed!")

def test_invalid_order_id():
    invalid_order_id = "invalid_order_123"

    assert order_details_tool.invoke(
        {"order_id": invalid_order_id}
    ) is None

    assert delivery_status_tool.invoke(
        {"order_id": invalid_order_id}
    ) is None

    assert customer_history_tool.invoke(
        {"order_id": invalid_order_id}
    ) is None


def test_policy_search():
    result = policy_search_tool.invoke(
        {"query": "refund"}
    )

    assert result is not None
    assert len(result) > 0


def test_valid_order_id():
    order_id = "e481f51cbdc54678b7cc49136f2d6af7"

    order = order_details_tool.invoke(
        {"order_id": order_id}
    )

    delivery = delivery_status_tool.invoke(
        {"order_id": order_id}
    )

    history = customer_history_tool.invoke(
        {"order_id": order_id}
    )

    assert order is not None
    assert delivery is not None
    assert history is not None


def test_policy_no_match():
    result = policy_search_tool.invoke(
        {"query": "weather"}
    )

    assert result == []


def test_ticket_creation_validation():

    # 1. Empty description.
    result = create_ticket(
        description="   ",
        category="delivery",
    )
    assert result["success"] is False
    assert "cannot be empty" in result["error"].lower()

    # 2. Non-string description.
    result = create_ticket(
        description=None,
        category="delivery",
    )
    assert result["success"] is False
    assert "must be a string" in result["error"].lower()

    # 3. Non-string category.
    result = create_ticket(
        description="Package is delayed",
        category=None,
    )
    assert result["success"] is False
    assert "must be a string" in result["error"].lower()

    # 4. Invalid category.
    result = create_ticket(
        description="Package is delayed",
        category="invalid_category",
    )
    assert result["success"] is False
    assert "invalid category" in result["error"].lower()

    # 5. Non-string order ID.
    result = create_ticket(
        description="Package is delayed",
        category="delivery",
        order_id=12345,
    )
    assert result["success"] is False
    assert "order id must be a string" in result["error"].lower()

    # 6. Blank optional order ID should become None.
    result = create_ticket(
        description="Package is delayed",
        category=" DELIVERY ",
        order_id="   ",
    )
    assert result["success"] is True
    assert result["order_id"] is None
    assert result["category"] == "delivery"
    assert result["status"] == "open"

    print("Ticket creation validation tests passed!")


def test_ticket_message_lifecycle():

    # Create an isolated test ticket.
    ticket = create_ticket(
        description="Automated message lifecycle test",
        category="delivery",
        order_id="TEST-MESSAGE-LIFECYCLE",
    )

    assert ticket["success"] is True
    ticket_id = ticket["ticket_id"]

    # 1. Empty ticket ID.
    result = add_ticket_message("", "customer", "Hello")
    assert result["success"] is False

    # 2. Non-string ticket ID.
    result = add_ticket_message(None, "customer", "Hello")
    assert result["success"] is False

    # 3. Non-string sender.
    result = add_ticket_message(ticket_id, None, "Hello")
    assert result["success"] is False

    # 4. Invalid sender.
    result = add_ticket_message(ticket_id, "admin", "Hello")
    assert result["success"] is False

    # 5. Empty message.
    result = add_ticket_message(ticket_id, "customer", "   ")
    assert result["success"] is False

    # 6. Non-string message.
    result = add_ticket_message(ticket_id, "customer", None)
    assert result["success"] is False

    # 7. Nonexistent ticket.
    result = add_ticket_message(
        "TKT-00000000",
        "customer",
        "Hello",
    )
    assert result["success"] is False
    assert result["error"] == "Ticket not found."

    # 8. Successfully add customer message.
    first = add_ticket_message(
        ticket_id,
        " CUSTOMER ",
        " My package has not arrived. ",
    )

    assert first["success"] is True
    assert first["sender"] == "customer"
    assert first["message"] == "My package has not arrived."

    # 9. Successfully add agent message.
    second = add_ticket_message(
        ticket_id,
        " AGENT ",
        "We have recorded your delivery concern.",
    )

    assert second["success"] is True
    assert second["sender"] == "agent"

    # 10. Retrieve conversation.
    conversation = get_ticket_messages(ticket_id)

    assert conversation["success"] is True
    assert conversation["count"] == 2

    messages = conversation["messages"]

    assert messages[0]["message"] == (
        "My package has not arrived."
    )
    assert messages[0]["sender"] == "customer"

    assert messages[1]["message"] == (
        "We have recorded your delivery concern."
    )
    assert messages[1]["sender"] == "agent"

    # 11. Validate retrieval input.
    result = get_ticket_messages(None)
    assert result["success"] is False

    result = get_ticket_messages("   ")
    assert result["success"] is False

    result = get_ticket_messages("TKT-00000000")
    assert result["success"] is False
    assert result["error"] == "Ticket not found."

    print("Ticket message lifecycle tests passed!")


def test_ticket_status_update():

    # Create a fresh test ticket.
    created = create_ticket_tool.invoke(
        {
            "description": "Automated status lifecycle test",
            "category": "delivery",
            "order_id": "TEST-TOOL-STATUS-LIFECYCLE",
        }
    )

    assert created["success"] is True

    ticket_id = created["ticket_id"]
    assert created["status"] == "open"

    # Helper to verify the actual database status.
    def verify_status(expected_status):
        ticket = ticket_lookup_tool.invoke(
            {"ticket_id": ticket_id}
        )

        assert ticket["success"] is True
        assert ticket["ticket"]["status"] == expected_status

    # 1. open -> in_progress
    result = update_ticket_status_tool.invoke(
        {
            "ticket_id": ticket_id,
            "new_status": "in_progress",
        }
    )

    assert result["success"] is True
    verify_status("in_progress")

    # 2. Invalid status name must fail.
    result = update_ticket_status_tool.invoke(
        {
            "ticket_id": ticket_id,
            "new_status": "pending",
        }
    )

    assert result["success"] is False
    verify_status("in_progress")

    # 3. in_progress -> closed must fail.
    result = update_ticket_status_tool.invoke(
        {
            "ticket_id": ticket_id,
            "new_status": "closed",
        }
    )

    assert result["success"] is False
    verify_status("in_progress")

    # 4. in_progress -> resolved
    result = update_ticket_status_tool.invoke(
        {
            "ticket_id": ticket_id,
            "new_status": "resolved",
        }
    )

    assert result["success"] is True
    verify_status("resolved")

    # 5. resolved -> in_progress
    result = update_ticket_status_tool.invoke(
        {
            "ticket_id": ticket_id,
            "new_status": "in_progress",
        }
    )

    assert result["success"] is True
    verify_status("in_progress")

    # 6. in_progress -> resolved again
    result = update_ticket_status_tool.invoke(
        {
            "ticket_id": ticket_id,
            "new_status": "resolved",
        }
    )

    assert result["success"] is True
    verify_status("resolved")

    # 7. resolved -> closed
    result = update_ticket_status_tool.invoke(
        {
            "ticket_id": ticket_id,
            "new_status": "closed",
        }
    )

    assert result["success"] is True
    verify_status("closed")

    # 8. Closed tickets cannot be reopened.
    result = update_ticket_status_tool.invoke(
        {
            "ticket_id": ticket_id,
            "new_status": "in_progress",
        }
    )

    assert result["success"] is False
    verify_status("closed")

    # 9. Setting the existing status should be a successful no-op.
    result = update_ticket_status_tool.invoke(
        {
            "ticket_id": ticket_id,
            "new_status": "closed",
        }
    )

    assert result["success"] is True
    assert result["status"] == "closed"
    verify_status("closed")

    print("Complete ticket status lifecycle tests passed!")

if __name__ == "__main__":
    test_invalid_order_id()
    test_policy_search()
    test_valid_order_id()
    test_policy_no_match()
    test_ticket_status_update()
    test_ticket_creation_validation()
    test_ticket_message_lifecycle()
    test_ticket_lookup_validation()
    test_ticket_list_validation()
    test_ticket_status_input_validation()

    print("All tool tests passed!")
    