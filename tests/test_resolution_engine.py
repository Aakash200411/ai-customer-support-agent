
from src.resolution.engine import build_delivery_decision
from src.resolution.schemas import IssueType, ConfidenceLevel


def test_delivered_but_customer_reports_non_receipt():
    decision = build_delivery_decision(
        order_status="delivered",
        actual_delivery_date="2017-10-10",
        estimated_delivery_date="2017-10-18",
        customer_reports_non_receipt=True,
        customer_reports_delay=True,
        delivery_estimate_passed=True,
        is_historical_data=True,
        policy_references=["DELIVERY_001"],
    )

    assert decision.issue_type == IssueType.NON_RECEIPT_AFTER_DELIVERED
    assert decision.human_review_required is True
    assert decision.confidence == ConfidenceLevel.MEDIUM
    assert "DELIVERY_001" in decision.policy_references

    assert any(
        "delivered status" in item.lower()
        for item in decision.evidence
    )

    assert any(
        "investigation" in item.lower()
        for item in decision.missing_information
    )

    print("Non-receipt after delivered test passed!")


def test_historical_order_with_delay_report():
    decision = build_delivery_decision(
        order_status="shipped",
        actual_delivery_date=None,
        estimated_delivery_date="2017-10-18",
        customer_reports_non_receipt=False,
        customer_reports_delay=True,
        delivery_estimate_passed=True,
        is_historical_data=True,
    )

    assert decision.issue_type == IssueType.DELIVERY_DELAY
    assert decision.human_review_required is True
    assert decision.confidence == ConfidenceLevel.LOW

    assert any(
        "historical" in item.lower()
        for item in decision.evidence
    )

    assert any(
        "current delivery status" in item.lower()
        for item in decision.missing_information
    )

    print("Historical delivery data test passed!")


def test_current_delivery_estimate_passed():
    decision = build_delivery_decision(
        order_status="shipped",
        actual_delivery_date=None,
        estimated_delivery_date="2026-12-05",
        customer_reports_non_receipt=False,
        customer_reports_delay=True,
        delivery_estimate_passed=True,
        is_historical_data=False,
    )

    assert decision.issue_type == IssueType.DELIVERY_DELAY
    assert decision.human_review_required is True
    assert decision.confidence == ConfidenceLevel.MEDIUM

    print("Current delayed delivery test passed!")


def test_estimated_delivery_date_not_passed():
    decision = build_delivery_decision(
        order_status="shipped",
        actual_delivery_date=None,
        estimated_delivery_date="2026-12-10",
        customer_reports_non_receipt=False,
        customer_reports_delay=True,
        delivery_estimate_passed=False,
        is_historical_data=False,
    )

    assert decision.issue_type == IssueType.DELIVERY_DELAY
    assert decision.human_review_required is False

    print("Delivery estimate not passed test passed!")


def test_insufficient_delivery_information():
    decision = build_delivery_decision(
        order_status=None,
        actual_delivery_date=None,
        estimated_delivery_date=None,
        customer_reports_non_receipt=False,
        customer_reports_delay=True,
        delivery_estimate_passed=None,
        is_historical_data=False,
    )

    assert decision.issue_type == IssueType.DELIVERY_DELAY
    assert decision.human_review_required is True
    assert decision.confidence == ConfidenceLevel.LOW

    print("Insufficient delivery information test passed!")


if __name__ == "__main__":
    test_delivered_but_customer_reports_non_receipt()
    test_historical_order_with_delay_report()
    test_current_delivery_estimate_passed()
    test_estimated_delivery_date_not_passed()
    test_insufficient_delivery_information()

    print("\nAll resolution engine tests passed!")
