
from pydantic import ValidationError

from src.resolution.schemas import (
    ResolutionDecision,
    IssueType,
    ConfidenceLevel,
)


def test_valid_resolution_decision():
    decision = ResolutionDecision(
        issue_type=IssueType.NON_RECEIPT_AFTER_DELIVERED,
        evidence=[
            "Customer reports that the package was not received.",
            "Historical order record shows delivered status.",
        ],
        missing_information=[
            "External delivery investigation result.",
        ],
        recommended_action=(
            "Ask an authorized human reviewer to investigate "
            "the delivery discrepancy."
        ),
        human_review_required=True,
        confidence=ConfidenceLevel.MEDIUM,
        policy_references=["DELIVERY_001"],
    )

    assert decision.issue_type == IssueType.NON_RECEIPT_AFTER_DELIVERED
    assert decision.human_review_required is True
    assert decision.confidence == ConfidenceLevel.MEDIUM
    assert "DELIVERY_001" in decision.policy_references

    print("Valid resolution decision test passed!")


def test_invalid_issue_type():
    try:
        ResolutionDecision(
            issue_type="fake_issue",
            recommended_action="Investigate the issue.",
            human_review_required=True,
            confidence="medium",
        )
    except ValidationError:
        print("Invalid issue type test passed!")
    else:
        raise AssertionError("Invalid issue type was accepted.")


def test_invalid_confidence():
    try:
        ResolutionDecision(
            issue_type=IssueType.DELIVERY_DELAY,
            recommended_action="Check the delivery record.",
            human_review_required=False,
            confidence="very_high",
        )
    except ValidationError:
        print("Invalid confidence test passed!")
    else:
        raise AssertionError("Invalid confidence was accepted.")


def test_unexpected_field():
    try:
        ResolutionDecision(
            issue_type=IssueType.OTHER,
            recommended_action="Review the issue.",
            human_review_required=True,
            confidence=ConfidenceLevel.LOW,
            refund_approved=True,
        )
    except ValidationError:
        print("Unexpected field rejection test passed!")
    else:
        raise AssertionError("Unexpected field was accepted.")


if __name__ == "__main__":
    test_valid_resolution_decision()
    test_invalid_issue_type()
    test_invalid_confidence()
    test_unexpected_field()

    print("\nAll resolution schema tests passed!")
