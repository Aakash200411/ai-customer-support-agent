
from unittest.mock import patch

from src.resolution.service import (
    analyze_ticket,
    collect_customer_text,
)
from src.resolution.schemas import IssueType


def test_missing_ticket():

    with patch(
        "src.resolution.service.get_ticket",
        return_value={
            "success": False,
            "error": "Ticket not found.",
        },
    ):

        result = analyze_ticket("TKT-INVALID")

    assert result["success"] is False
    assert result["error"] == "Ticket not found."

    print("Missing ticket test passed!")


def test_ticket_retrieval_failure():

    with patch(
        "src.resolution.service.get_ticket",
        return_value={
            "success": False,
            "error": "Database unavailable.",
        },
    ):

        result = analyze_ticket("TKT-ERROR")

    assert result["success"] is False
    assert result["error"] == "Database unavailable."

    print("Ticket retrieval failure test passed!")


def test_conversation_retrieval_failure():

    fake_ticket = {
        "ticket_id": "TEST-MESSAGES-ERROR",
        "category": "refund",
        "description": "Customer requests a refund.",
        "order_id": None,
        "status": "open",
    }

    with patch(
        "src.resolution.service.get_ticket",
        return_value={
            "success": True,
            "ticket": fake_ticket,
        },
    ), patch(
        "src.resolution.service.get_ticket_messages",
        return_value={
            "success": False,
            "error": "Unable to retrieve conversation.",
        },
    ):

        result = analyze_ticket(fake_ticket["ticket_id"])

    assert result["success"] is False
    assert result["error"] == "Unable to retrieve conversation."

    print("Conversation retrieval failure test passed!")


def test_order_not_found():

    fake_ticket = {
        "ticket_id": "TEST-ORDER-MISSING",
        "category": "refund",
        "description": "Customer requests a refund.",
        "order_id": "INVALID-ORDER-ID",
        "status": "open",
    }

    with patch(
        "src.resolution.service.get_ticket",
        return_value={
            "success": True,
            "ticket": fake_ticket,
        },
    ), patch(
        "src.resolution.service.get_ticket_messages",
        return_value={
            "success": True,
            "messages": [],
        },
    ), patch(
        "src.resolution.service.get_order_details",
        return_value=None,
    ), patch(
        "src.resolution.service.check_delivery_status",
        return_value=None,
    ), patch(
        "src.resolution.service.search_support_policy",
        return_value=[],
    ):

        result = analyze_ticket(fake_ticket["ticket_id"])

    assert result["success"] is True
    assert result["order_found"] is False
    assert result["order"] is None
    assert result["delivery"] is None
    assert result["decision"].issue_type == IssueType.REFUND_REQUEST

    assert any(
        "order status is unavailable" in item.lower()
        for item in result["decision"].missing_information
    )

    print("Missing order test passed!")


def test_ticket_without_order_id():

    fake_ticket = {
        "ticket_id": "TEST-NO-ORDER",
        "category": "refund",
        "description": "Customer requests a refund.",
        "order_id": None,
        "status": "open",
    }

    with patch(
        "src.resolution.service.get_ticket",
        return_value={
            "success": True,
            "ticket": fake_ticket,
        },
    ), patch(
        "src.resolution.service.get_ticket_messages",
        return_value={
            "success": True,
            "messages": [],
        },
    ), patch(
        "src.resolution.service.search_support_policy",
        return_value=[],
    ):

        result = analyze_ticket(fake_ticket["ticket_id"])

    assert result["success"] is True
    assert result["order_found"] is False
    assert result["order"] is None
    assert result["delivery"] is None

    print("Ticket without order ID test passed!")


def test_delivery_ticket_without_clear_concern():

    fake_ticket = {
        "ticket_id": "TEST-UNCLEAR-DELIVERY",
        "category": "delivery",
        "description": "I need help with my order.",
        "order_id": None,
        "status": "open",
    }

    with patch(
        "src.resolution.service.get_ticket",
        return_value={
            "success": True,
            "ticket": fake_ticket,
        },
    ), patch(
        "src.resolution.service.get_ticket_messages",
        return_value={
            "success": True,
            "messages": [],
        },
    ), patch(
        "src.resolution.service.search_support_policy",
        return_value=[],
    ):

        result = analyze_ticket(fake_ticket["ticket_id"])

    assert result["decision"].human_review_required is True
    assert result["decision"].confidence.value == "low"

    assert any(
        "more information" in item.lower()
        for item in result["decision"].missing_information
    )

    print("Unclear delivery concern test passed!")

def test_malformed_conversation_messages():

    ticket = {
        "description": "Customer reports a delayed package."
    }

    messages = [
        {
            "sender": "customer",
            "message": "My package has not arrived.",
        },
        {
            "sender": "customer",
        },
        {
            "message": "I want a refund.",
        },
        {
            "sender": "customer",
            "message": "",
        },
        None,
        "Unexpected message format",
        {
            "sender": "agent",
            "message": "Customer may request a cancellation.",
        },
    ]

    customer_text = collect_customer_text(ticket, messages)

    assert "delayed package" in customer_text
    assert "has not arrived" in customer_text

    assert "refund" not in customer_text.lower()
    assert "cancellation" not in customer_text.lower()

    print("Malformed conversation messages test passed!")

if __name__ == "__main__":

    test_missing_ticket()
    test_ticket_retrieval_failure()
    test_conversation_retrieval_failure()
    test_order_not_found()
    test_ticket_without_order_id()
    test_delivery_ticket_without_clear_concern()
    test_malformed_conversation_messages()

    print("\nAll resolution service edge-case tests passed!")
