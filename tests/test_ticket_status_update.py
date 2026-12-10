
from src.data.ticket_data import (
    create_ticket,
    get_ticket,
    update_ticket_status,
)


def run_test():
    # 1. Create a test ticket
    created = create_ticket(
        description="Testing ticket status lifecycle",
        category="delivery",
        order_id="TEST-STATUS-001",
    )

    assert created["success"] is True

    ticket_id = created["ticket_id"]
    print("Ticket created:", ticket_id)

    # 2. Open -> In progress
    result = update_ticket_status(ticket_id, "in_progress")
    assert result["success"] is True
    assert result["status"] == "in_progress"
    print("Open -> In progress: PASSED")

    # 3. In progress -> Resolved
    result = update_ticket_status(ticket_id, "resolved")
    assert result["success"] is True
    assert result["status"] == "resolved"
    print("In progress -> Resolved: PASSED")

    # 4. Resolved -> Closed
    result = update_ticket_status(ticket_id, "closed")
    assert result["success"] is True
    assert result["status"] == "closed"
    print("Resolved -> Closed: PASSED")

    # 5. Closed -> Open should fail
    result = update_ticket_status(ticket_id, "open")
    assert result["success"] is False
    print("Closed -> Open rejected: PASSED")

    # 6. Invalid status should fail
    result = update_ticket_status(ticket_id, "pending")
    assert result["success"] is False
    print("Invalid status rejected: PASSED")

    # 7. Verify final database status
    final_ticket = get_ticket(ticket_id)

    assert final_ticket["success"] is True
    assert final_ticket["ticket"]["status"] == "closed"

    print("Final database status:", final_ticket["ticket"]["status"])
    print("\nAll ticket status tests passed!")


if __name__ == "__main__":
    run_test()
