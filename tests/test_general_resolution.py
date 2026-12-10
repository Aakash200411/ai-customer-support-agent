
from src.resolution.engine import build_general_decision
from src.resolution.schemas import IssueType, ConfidenceLevel


def test_refund_request():
    decision = build_general_decision(
        issue_type=IssueType.REFUND_REQUEST,
        customer_description="I want a refund for my order.",
        order_status="delivered",
        policy_references=["REFUND_001"],
    )

    assert decision.issue_type == IssueType.REFUND_REQUEST
    assert decision.human_review_required is True
    assert decision.confidence == ConfidenceLevel.MEDIUM
    assert "REFUND_001" in decision.policy_references

    assert "human review" in decision.recommended_action.lower()
    assert "promise" in decision.recommended_action.lower()

    print("Refund request test passed!")


def test_return_request():
    decision = build_general_decision(
        issue_type=IssueType.RETURN_REQUEST,
        customer_description="I want to return the product.",
        order_status="delivered",
        policy_references=["RETURN_001"],
    )

    assert decision.issue_type == IssueType.RETURN_REQUEST
    assert decision.human_review_required is True

    assert any(
        "reason" in item.lower()
        for item in decision.missing_information
    )

    assert "eligibility" in decision.recommended_action.lower()

    print("Return request test passed!")


def test_cancellation_request():
    decision = build_general_decision(
        issue_type=IssueType.CANCELLATION,
        customer_description="Please cancel my order.",
        order_status="processing",
        policy_references=["CANCEL_001"],
    )

    assert decision.issue_type == IssueType.CANCELLATION
    assert decision.human_review_required is True

    assert "approval" in decision.recommended_action.lower()

    print("Cancellation request test passed!")


def test_already_cancelled_order():
    decision = build_general_decision(
        issue_type=IssueType.CANCELLATION,
        customer_description="Is my order cancelled?",
        order_status="canceled",
        policy_references=["CANCEL_001"],
    )

    assert decision.issue_type == IssueType.CANCELLATION
    assert decision.human_review_required is True

    assert "already shows canceled" in decision.recommended_action.lower()

    print("Already cancelled order test passed!")


def test_damaged_product():
    decision = build_general_decision(
        issue_type=IssueType.DAMAGED_ITEM,
        customer_description="The product arrived broken.",
        order_status="delivered",
        policy_references=["DAMAGE_001"],
    )

    assert decision.issue_type == IssueType.DAMAGED_ITEM
    assert decision.human_review_required is True

    assert any(
        "description" in item.lower()
        for item in decision.missing_information
    )

    assert "guaranteeing" in decision.recommended_action.lower()

    print("Damaged product test passed!")


def test_payment_issue():
    decision = build_general_decision(
        issue_type=IssueType.PAYMENT_ISSUE,
        customer_description="My payment was deducted twice.",
        order_status="delivered",
    )

    assert decision.issue_type == IssueType.PAYMENT_ISSUE
    assert decision.human_review_required is True
    assert decision.confidence == ConfidenceLevel.LOW

    assert any(
        "payment" in item.lower()
        for item in decision.missing_information
    )

    print("Payment issue test passed!")


def test_unsupported_issue():
    decision = build_general_decision(
        issue_type=IssueType.OTHER,
        customer_description="I have a general question.",
    )

    assert decision.issue_type == IssueType.OTHER
    assert decision.human_review_required is True
    assert decision.confidence == ConfidenceLevel.LOW

    print("Unsupported issue test passed!")

def test_invalid_policy_reference_is_rejected():
    decision = build_general_decision(
        issue_type=IssueType.REFUND_REQUEST,
        customer_description="I want a refund.",
        policy_references=[
            "REFUND_001",
            "FAKE_POLICY_999",
        ],
    )

    assert "REFUND_001" in decision.policy_references
    assert "FAKE_POLICY_999" not in decision.policy_references

    print("Invalid policy reference test passed!")

if __name__ == "__main__":
    test_refund_request()
    test_return_request()
    test_cancellation_request()
    test_already_cancelled_order()
    test_damaged_product()
    test_payment_issue()
    test_unsupported_issue()
    test_invalid_policy_reference_is_rejected()

    print("\nAll general resolution tests passed!")
