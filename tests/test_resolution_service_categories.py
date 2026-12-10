from unittest.mock import patch

from src.resolution.service import (
    analyze_ticket,
    collect_customer_text,
    detect_category_mismatch,
)
from src.resolution.schemas import IssueType, ConfidenceLevel


def test_general_ticket_categories():

    test_cases = {
        "refund": {
            "issue_type": IssueType.REFUND_REQUEST,
            "policy_id": "REFUND_001",
            "human_review": True,
            "confidence": ConfidenceLevel.MEDIUM,
            "recommendation_contains": "human review",
        },
        "return": {
            "issue_type": IssueType.RETURN_REQUEST,
            "policy_id": "RETURN_001",
            "human_review": True,
            "confidence": ConfidenceLevel.MEDIUM,
            "recommendation_contains": "return",
        },
        "cancellation": {
            "issue_type": IssueType.CANCELLATION,
            "policy_id": "CANCEL_001",
            "human_review": True,
            "confidence": ConfidenceLevel.MEDIUM,
            "recommendation_contains": "cancellation",
        },
        "damaged_item": {
            "issue_type": IssueType.DAMAGED_ITEM,
            "policy_id": "DAMAGE_001",
            "human_review": True,
            "confidence": ConfidenceLevel.MEDIUM,
            "recommendation_contains": "replacement",
        },
        "payment": {
            "issue_type": IssueType.PAYMENT_ISSUE,
            "policy_id": None,
            "human_review": True,
            "confidence": ConfidenceLevel.LOW,
            "recommendation_contains": "payment",
        },
        "other": {
            "issue_type": IssueType.OTHER,
            "policy_id": None,
            "human_review": True,
            "confidence": ConfidenceLevel.LOW,
            "recommendation_contains": "additional information",
        },
    }

    for category, expected in test_cases.items():

        fake_ticket = {
            "ticket_id": f"TEST-{category.upper()}",
            "category": category,
            "description": f"Customer reports a {category} issue.",
            "order_id": None,
            "status": "open",
        }

        fake_messages = [
            {
                "sender": "customer",
                "message": f"I need help with my {category} issue.",
            }
        ]

        def fake_policy_search(query, max_results=3):

            if expected["policy_id"] is None:
                return []

            return [
                {
                    "policy_id": expected["policy_id"],
                    "topic": category,
                    "title": f"Demo {category} policy",
                    "content": "Mock policy content for testing.",
                    "demo_policy": True,
                    "score": 1,
                }
            ]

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
                "messages": fake_messages,
            },
        ), patch(
            "src.resolution.service.search_support_policy",
            side_effect=fake_policy_search,
        ):

            result = analyze_ticket(fake_ticket["ticket_id"])

        assert result["success"] is True
        assert result["order_found"] is False

        decision = result["decision"]

        # Validate classification.
        assert decision.issue_type == expected["issue_type"]

        # Validate retrieved policies.
        expected_policy_references = (
            [expected["policy_id"]]
            if expected["policy_id"]
            else []
        )

        assert decision.policy_references == expected_policy_references

        # Validate human-review requirement.
        assert decision.human_review_required == expected["human_review"]

        # Validate confidence.
        assert decision.confidence == expected["confidence"]

        # Validate recommendation.
        assert (
            expected["recommendation_contains"]
            in decision.recommended_action.lower()
        )

        # An order status should be reported as missing.
        assert any(
            "order status is unavailable" in item.lower()
            for item in decision.missing_information
        )

        print(f"{category.capitalize()} category test passed!")

    print("\nAll general resolution service tests passed!")


def test_ticket_category_mismatches():

    test_cases = [
        {
            "category": "refund",
            "description": "Customer wants a refund.",
            "message": "My package hasn't arrived. Please investigate.",
            "expected_detected": "delivery",
        },
        {
            "category": "delivery",
            "description": "Customer reports a delivery issue.",
            "message": "I want a refund. Please give me my money back.",
            "expected_detected": "refund",
        },
        {
            "category": "damaged_item",
            "description": "Customer reports a damaged item.",
            "message": "Please cancel my order.",
            "expected_detected": "cancellation",
        },
    ]

    for index, case in enumerate(test_cases):

        fake_ticket = {
            "ticket_id": f"TEST-MISMATCH-{index}",
            "category": case["category"],
            "description": case["description"],
            "order_id": None,
            "status": "open",
        }

        fake_messages = [
            {
                "sender": "customer",
                "message": case["message"],
            }
        ]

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
                "messages": fake_messages,
            },
        ):

            result = analyze_ticket(fake_ticket["ticket_id"])

        assert result["success"] is True

        decision = result["decision"]

        assert decision.issue_type == IssueType.OTHER
        assert decision.human_review_required is True
        assert decision.confidence == ConfidenceLevel.LOW
        assert decision.policy_references == []

        assert any(
            case["expected_detected"] in item.lower()
            for item in decision.evidence
        )

        assert any(
            "primary issue" in item.lower()
            for item in decision.missing_information
        )

        assert "clarify" in decision.recommended_action.lower()

        print(
            f"{case['category'].capitalize()} mismatch test passed!"
        )

    print("\nAll ticket category mismatch tests passed!")


def test_category_mismatch_false_positives():

    test_cases = [
        {
            "category": "return",
            "description": "Customer wants to return an item.",
            "message": (
                "My package arrived late, but I received it. "
                "I want to return it."
            ),
            "expected_policy_id": "RETURN_001",
        },
        {
            "category": "refund",
            "description": "Customer asks about a refund.",
            "message": (
                "I already received my refund. "
                "I just want to confirm the amount."
            ),
            "expected_policy_id": "REFUND_001",
        },
        {
            "category": "cancellation",
            "description": "Customer has a cancellation question.",
            "message": (
                "My order was already cancelled. "
                "I want to understand the cancellation status."
            ),
            "expected_policy_id": "CANCEL_001",
        },
    ]

    for index, case in enumerate(test_cases):

        fake_ticket = {
            "ticket_id": f"TEST-FALSE-POSITIVE-{index}",
            "category": case["category"],
            "description": case["description"],
            "order_id": None,
            "status": "open",
        }

        fake_messages = [
            {
                "sender": "customer",
                "message": case["message"],
            }
        ]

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
                "messages": fake_messages,
            },
        ):

            result = analyze_ticket(fake_ticket["ticket_id"])

        assert result["success"] is True

        decision = result["decision"]

        assert decision.issue_type != IssueType.OTHER
        assert decision.confidence == ConfidenceLevel.MEDIUM
        assert decision.policy_references == [
            case["expected_policy_id"]
        ]

        print(
            f"{case['category'].capitalize()} false-positive test passed!"
        )

    print("\nAll category false-positive tests passed!")
def test_category_relationships():

    cases = [
        {
            "category": "damaged_item",
            "message": "The product is broken. I want to return it.",
            "expected_mismatch": False,
            "expected_categories": ["return", "damaged_item"],
        },
        {
            "category": "return",
            "message": "I want to return this defective product.",
            "expected_mismatch": False,
            "expected_categories": ["return", "damaged_item"],
        },
        {
            "category": "delivery",
            "message": "My package has not arrived. I also want a refund.",
            "expected_mismatch": True,
            "expected_categories": ["refund", "delivery"],
        },
        {
            "category": "refund",
            "message": "I want my money back because my package never arrived.",
            "expected_mismatch": False,
            "expected_categories": ["refund", "delivery"],
        },
    ]

    for case in cases:

        result = detect_category_mismatch(
            case["category"],
            case["message"],
        )

        assert result["has_mismatch"] == case["expected_mismatch"], (
            f"Unexpected mismatch result for: {case['message']}"
        )

        assert result["detected_categories"] == case["expected_categories"], (
            f"Unexpected detected categories for: {case['message']}"
        )

        print(
            f"Category relationship test passed: "
            f"{case['category']}"
        )

    print("All category relationship tests passed!")

def test_agent_messages_are_excluded():

    ticket = {
        "description": "Customer reports that the package has not arrived."
    }

    messages = [
        {
            "sender": "customer",
            "message": "I still haven't received my package.",
        },
        {
            "sender": "agent",
            "message": "The customer may also request a refund.",
        },
        {
            "sender": "unknown",
            "message": "Cancel the order immediately.",
        },
    ]

    customer_text = collect_customer_text(ticket, messages)

    # Customer information must be included.
    assert "package has not arrived" in customer_text
    assert "haven't received my package" in customer_text

    # Agent and unknown-sender messages must be excluded.
    assert "refund" not in customer_text.lower()
    assert "cancel" not in customer_text.lower()

    # Excluded messages must not influence category detection.
    result = detect_category_mismatch(
        "delivery",
        customer_text,
    )

    assert result["has_mismatch"] is False
    assert result["detected_categories"] == ["delivery"]

    print("Agent message exclusion test passed!")

def test_negated_requests_do_not_create_category_mismatches():

    cases = [
        ("delivery", "I don't want a refund."),
        ("damaged_item", "I don't want to cancel my order."),
        ("delivery", "I am not requesting a refund."),
        ("refund", "I don't want a refund."),
    ]

    for category, message in cases:
        result = detect_category_mismatch(category, message)

        assert result["has_mismatch"] is False
        assert result["detected_categories"] == []

def test_negated_request_does_not_hide_positive_request():

    cases = [
        (
            "delivery",
            "I don't want a refund, but I want to cancel my order.",
            ["cancellation"],
        ),
        (
            "delivery",
            "I don't want a refund, but please give me my money back.",
            ["refund"],
        ),
        (
            "damaged_item",
            "I don't want to cancel my order, but I want a refund.",
            ["refund"],
        ),
    ]

    for category, message, expected_categories in cases:
        result = detect_category_mismatch(category, message)

        assert result["detected_categories"] == expected_categories
        assert result["has_mismatch"] is True
        
if __name__ == "__main__":
    test_general_ticket_categories()
    test_ticket_category_mismatches()
    test_category_mismatch_false_positives()
    test_category_relationships()
    test_agent_messages_are_excluded()
