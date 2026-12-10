from src.resolution.schemas import (
    ResolutionDecision,
    IssueType,
    ConfidenceLevel,
)

from src.data.policy_data import POLICIES


def validate_policy_references(
    policy_references: list[str] | None,
) -> list[str]:
    """
    Keep only policy IDs that exist in the loaded policy dataset.
    """

    if not policy_references:
        return []

    available_policy_ids = {
        policy["policy_id"]
        for policy in POLICIES
    }

    return [
        policy_id
        for policy_id in policy_references
        if policy_id in available_policy_ids
    ]


def build_delivery_decision(
    order_status: str | None,
    actual_delivery_date: str | None,
    estimated_delivery_date: str | None,
    customer_reports_non_receipt: bool,
    customer_reports_delay: bool,
    delivery_estimate_passed: bool | None,
    is_historical_data: bool,
    policy_references: list[str] | None = None,
) -> ResolutionDecision:
    """
    Build a structured recommendation for a delivery-related issue.

    This function evaluates supplied evidence only.
    It does not retrieve live tracking information or modify tickets.
    """

    evidence = []
    missing_information = []
    policy_references = validate_policy_references(
        policy_references
    )

    normalized_status = (
        order_status.strip().lower()
        if order_status
        else None
    )

    # Scenario 1:
    # The order is marked delivered, but the customer
    # reports that they did not receive the package.

    if (
        normalized_status == "delivered"
        and customer_reports_non_receipt
    ):
        evidence.append(
            "The available order record shows delivered status."
        )

        if actual_delivery_date:
            evidence.append(
                f"The recorded actual delivery date is "
                f"{actual_delivery_date}."
            )
        else:
            missing_information.append(
                "The actual delivery date is unavailable."
            )

        evidence.append(
            "The customer reports that the package was not received."
        )

        missing_information.append(
            "The result of an external delivery investigation."
        )

        missing_information.append(
            "Independent confirmation of the delivery."
        )

        return ResolutionDecision(
            issue_type=IssueType.NON_RECEIPT_AFTER_DELIVERED,
            evidence=evidence,
            missing_information=missing_information,
            recommended_action=(
                "The delivery discrepancy would need to be investigated "
                "by an authorized support representative through the "
                "company's actual support process. This demo app cannot "
                "submit or route the issue. Do not assume that the "
                "customer personally received the package."
            ),
            human_review_required=True,
            confidence=ConfidenceLevel.MEDIUM,
            policy_references=policy_references,
        )

    # Scenario 2:
    # The customer reports a delay and the order is not
    # recorded as delivered.

    if (
        customer_reports_delay
        and normalized_status != "delivered"
    ):
        if normalized_status:
            evidence.append(
                f"The available order record shows status: "
                f"{normalized_status}."
            )
        else:
            missing_information.append(
                "The order status is unavailable."
            )

        if estimated_delivery_date:
            evidence.append(
                f"The recorded estimated delivery date is "
                f"{estimated_delivery_date}."
            )
        else:
            missing_information.append(
                "The estimated delivery date is unavailable."
            )

        if is_historical_data:
            evidence.append(
                "The available order information is historical "
                "and cannot establish the current delivery status."
            )

            missing_information.append(
                "A current delivery status from an authorized "
                "external source."
            )

            return ResolutionDecision(
                issue_type=IssueType.DELIVERY_DELAY,
                evidence=evidence,
                missing_information=missing_information,
                recommended_action=(
                    "Explain that the available historical data "
                    "cannot confirm the current delivery situation. "
                    "A support representative would need to verify "
                    "the latest delivery status through the company's "
                    "actual support process. This demo app cannot "
                    "submit or route the issue."
                ),
                human_review_required=True,
                confidence=ConfidenceLevel.LOW,
                policy_references=policy_references,
            )

        if delivery_estimate_passed is True:
            evidence.append(
                "The supplied current delivery information "
                "indicates that the estimated delivery date has passed."
            )

            missing_information.append(
                "The latest carrier or delivery-service update."
            )

            return ResolutionDecision(
                issue_type=IssueType.DELIVERY_DELAY,
                evidence=evidence,
                missing_information=missing_information,
                recommended_action=(
                    "The delayed delivery would need to be investigated "
                    "by an authorized support representative using "
                    "current external delivery information through "
                    "the company's actual support process. This demo "
                    "app cannot submit or route the issue."
                ),
                human_review_required=True,
                confidence=ConfidenceLevel.MEDIUM,
                policy_references=policy_references,
            )

        if delivery_estimate_passed is False:
            return ResolutionDecision(
                issue_type=IssueType.DELIVERY_DELAY,
                evidence=evidence,
                missing_information=missing_information,
                recommended_action=(
                    "Inform the customer that the supplied delivery "
                    "estimate has not yet passed. This demo app does "
                    "not monitor live delivery status; the customer "
                    "would need to check an authorized delivery-status "
                    "source for updates."
                ),
                human_review_required=False,
                confidence=ConfidenceLevel.MEDIUM,
                policy_references=policy_references,
            )

        missing_information.append(
            "Confirmation of whether the estimated delivery date "
            "has passed."
        )

        return ResolutionDecision(
            issue_type=IssueType.DELIVERY_DELAY,
            evidence=evidence,
            missing_information=missing_information,
            recommended_action=(
                "The delivery estimate and current order status "
                "would need to be verified through the company's "
                "actual support process before determining whether "
                "the shipment is delayed. This demo app cannot "
                "perform that verification."
            ),
            human_review_required=True,
            confidence=ConfidenceLevel.LOW,
            policy_references=policy_references,
        )

    # No supported delivery scenario could be established.

    return ResolutionDecision(
        issue_type=IssueType.OTHER,
        evidence=evidence,
        missing_information=[
            "More information about the customer's delivery concern."
        ],
        recommended_action=(
            "Gather the relevant delivery details before "
            "recommending a resolution. If the concern cannot "
            "be clarified, an authorized support representative "
            "would need to assess it through the company's actual "
            "support process. This demo app cannot submit or route "
            "the ticket."
        ),
        human_review_required=True,
        confidence=ConfidenceLevel.LOW,
        policy_references=policy_references,
    )


def build_general_decision(
    issue_type: IssueType,
    customer_description: str,
    order_status: str | None = None,
    policy_references: list[str] | None = None,
) -> ResolutionDecision:
    """
    Build structured decisions for non-delivery support issues.

    Recommendations are based on the supplied issue category
    and retrieved demo policy references.

    This function never approves or executes customer requests.
    """

    evidence = []
    missing_information = []
    policy_references = validate_policy_references(
        policy_references
    )

    normalized_status = (
        order_status.strip().lower()
        if order_status
        else None
    )

    evidence.append(
        f"Customer reported: {customer_description}"
    )

    if order_status:
        evidence.append(
            f"Available order status: {normalized_status}."
        )
    else:
        missing_information.append(
            "Recorded order status is unavailable."
        )

    # Refund request
    if issue_type == IssueType.REFUND_REQUEST:

        missing_information.append(
            "Human review of the refund request."
        )

        return ResolutionDecision(
            issue_type=issue_type,
            evidence=evidence,
            missing_information=missing_information,
            recommended_action=(
                "Explain that a human review of the refund request "
                "would need to take place through the company's actual "
                "support process. This demo app cannot submit or route "
                "the request. Do not promise approval, a refund amount, "
                "or completion."
            ),
            human_review_required=True,
            confidence=ConfidenceLevel.MEDIUM,
            policy_references=policy_references,
        )

    # Return request
    if issue_type == IssueType.RETURN_REQUEST:

        missing_information.extend([
            "Order ID, if not already available.",
            "Customer's reason for requesting the return.",
            "Human review of the return request.",
        ])

        return ResolutionDecision(
            issue_type=issue_type,
            evidence=evidence,
            missing_information=missing_information,
            recommended_action=(
                "Collect the order ID and reason for the return "
                "if they are not already available. A human support "
                "representative would need to review the request through "
                "the company's actual support process. This demo app "
                "cannot refer or route the request. Do not invent "
                "eligibility rules or timelines."
            ),
            human_review_required=True,
            confidence=ConfidenceLevel.MEDIUM,
            policy_references=policy_references,
        )

    # Cancellation request
    if issue_type == IssueType.CANCELLATION:

        if not normalized_status:
            missing_information.append(
                "Verified order status before discussing cancellation."
            )

        missing_information.append(
            "Human approval for any cancellation action."
        )

        if normalized_status == "canceled":
            recommendation = (
                "The available order record already shows canceled "
                "status. Explain that recorded status without "
                "claiming any additional action."
            )
        else:
            recommendation = (
                "Explain that cancellation requires human approval "
                "through the company's actual support process. This "
                "demo app cannot request or obtain that approval. "
                "An authorized reviewer must check the recorded "
                "order status before any cancellation action."
            )

        return ResolutionDecision(
            issue_type=issue_type,
            evidence=evidence,
            missing_information=missing_information,
            recommended_action=recommendation,
            human_review_required=True,
            confidence=ConfidenceLevel.MEDIUM,
            policy_references=policy_references,
        )

    # Damaged or incorrect product
    if issue_type == IssueType.DAMAGED_ITEM:

        missing_information.extend([
            "Order ID, if not already available.",
            "Description of the damaged or incorrect product.",
            "Human review of the reported issue.",
        ])

        return ResolutionDecision(
            issue_type=issue_type,
            evidence=evidence,
            missing_information=missing_information,
            recommended_action=(
                "Acknowledge the reported issue and collect the "
                "order ID and problem description if missing. "
                "Photographs may be requested through the company's "
                "actual support process. A human support representative "
                "would need to review the issue outside this demo app. "
                "This app cannot refer or route the issue or be "
                "interpreted as guaranteeing a replacement or refund."
            ),
            human_review_required=True,
            confidence=ConfidenceLevel.MEDIUM,
            policy_references=policy_references,
        )

    # Payment issue
    if issue_type == IssueType.PAYMENT_ISSUE:

        missing_information.extend([
            "Relevant order and payment record.",
            "Details of the payment problem.",
            "Authorized review of the payment discrepancy.",
        ])

        return ResolutionDecision(
            issue_type=issue_type,
            evidence=evidence,
            missing_information=missing_information,
            recommended_action=(
                "Gather the relevant order ID and a description "
                "of the payment issue. An authorized representative "
                "would need to review the discrepancy through the "
                "company's actual support process. This demo app "
                "cannot refer or route the issue. Do not claim that "
                "a payment or refund has been processed without a "
                "verified system record."
            ),
            human_review_required=True,
            confidence=ConfidenceLevel.LOW,
            policy_references=policy_references,
        )

    # Unsupported issue category
    missing_information.append(
        "More information about the customer's issue."
    )

    return ResolutionDecision(
        issue_type=IssueType.OTHER,
        evidence=evidence,
        missing_information=missing_information,
        recommended_action=(
            "Gather additional information before recommending "
            "a specific resolution."
        ),
        human_review_required=True,
        confidence=ConfidenceLevel.LOW,
        policy_references=policy_references,
    )