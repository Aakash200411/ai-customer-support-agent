import re
from src.data.ticket_data import (
    get_ticket,
    get_ticket_messages,
)

from src.data.olist_data import (
    get_order_details,
    check_delivery_status,
)

from src.data.policy_data import search_support_policy

from src.resolution.engine import (
    build_delivery_decision,
    build_general_decision,
)

from src.resolution.schemas import (
    IssueType,
    ConfidenceLevel,
)



def collect_customer_text(ticket, messages):
    """
    Combine the ticket description and valid customer messages.

    Ignore malformed conversation entries and exclude messages
    from agents or unknown senders.
    """

    text_parts = []

    description = ticket.get("description", "") if isinstance(ticket, dict) else ""

    if isinstance(description, str) and description.strip():
        text_parts.append(description.strip())

    for message in messages:

        # Skip entries that are not dictionaries.
        if not isinstance(message, dict):
            continue

        # Only use messages explicitly sent by the customer.
        if message.get("sender") != "customer":
            continue

        content = message.get("message", "")

        # Only include non-empty text messages.
        if isinstance(content, str) and content.strip():
            text_parts.append(content.strip())

    return " ".join(text_parts)


def classify_ticket_category(category):
    """
    Map the stored ticket category to a supported issue type.
    """

    category_mapping = {
        "refund": IssueType.REFUND_REQUEST,
        "return": IssueType.RETURN_REQUEST,
        "cancellation": IssueType.CANCELLATION,
        "damaged_item": IssueType.DAMAGED_ITEM,
        "payment": IssueType.PAYMENT_ISSUE,
        "other": IssueType.OTHER,
    }

    return category_mapping.get(
        str(category).strip().lower(),
        IssueType.OTHER,
    )




def detect_category_mismatch(category, customer_text):
    """
    Detect clear conflicts between the stored ticket category
    and the customer's explicitly stated requests.

    Compatible issue categories and underlying reasons are
    handled separately to reduce false positives.
    """

    text = customer_text.lower()

    request_phrases = {
        "refund": [
            "request a refund",
            "want a refund",
            "money back",
            "give me my money back",
        ],
        "return": [
            "want to return",
            "request a return",
            "send it back",
        ],
        "cancellation": [
            "cancel my order",
            "want to cancel",
            "request cancellation",
        ],
        "damaged_item": [
            "item is damaged",
            "product is damaged",
            "item is broken",
            "product is broken",
            "received a defective item",
            "defective product",
            "item is defective",
            "product is defective",
            "item is faulty",
            "product is faulty",
        ],
        "delivery": [
            "package has not arrived",
            "package hasn't arrived",
            "package never arrived",
            "never received my package",
            "haven't received my package",
            "have not received my package",
            "order is delayed",
            "delivery is delayed",
        ],
    }

    completed_action_phrases = {
        "refund": [
            "already received my refund",
            "refund has been processed",
            "refund was completed",
        ],
        "return": [
            "already returned the item",
            "item has been returned",
        ],
        "cancellation": [
            "order is already cancelled",
            "order was already cancelled",
        ],
    }

    detected_categories = []

    for detected_category, phrases in request_phrases.items():

        matched_request = False

        for phrase in phrases:
            pattern = (
                r"\b(?:don't|do not|not|never|no longer)"
                r"(?:\s+\w+){0,3}\s+"
                + re.escape(phrase)
            )

            # Find every occurrence of this request phrase.
            matches = list(
                re.finditer(re.escape(phrase), text)
            )

            # Count it only if at least one occurrence
            # is not directly preceded by a negation.
            if any(
                not re.search(pattern, text[max(0, match.start() - 30):match.end()])
                for match in matches
            ):
                matched_request = True
                break

        completed_action = any(
            phrase in text
            for phrase in completed_action_phrases.get(
                detected_category, []
            )
        )

        if matched_request and not completed_action:
            detected_categories.append(detected_category)

    # A return request and a damaged-item report can be
    # compatible parts of the same customer concern.
    compatible_pairs = {
        frozenset({"return", "damaged_item"}),
    }

    # A delivery problem can be the reason for a refund,
    # rather than a separate request.
    refund_delivery_reason_phrases = [
        "because my package",
        "because the package",
        "because my order",
        "because the order",
        "because it never arrived",
        "because it hasn't arrived",
        "because it has not arrived",
    ]

    refund_is_due_to_delivery = (
        "refund" in detected_categories
        and "delivery" in detected_categories
        and any(
            phrase in text
            for phrase in refund_delivery_reason_phrases
        )
    )

    conflicting_categories = []

    for detected_category in detected_categories:

        if detected_category == category:
            continue

        pair = frozenset({category, detected_category})

        if pair in compatible_pairs:
            continue

        if (
            detected_category == "delivery"
            and refund_is_due_to_delivery
            and category == "refund"
        ):
            continue

        conflicting_categories.append(detected_category)

    return {
        "has_mismatch": bool(conflicting_categories),
        "detected_categories": detected_categories,
    }

def detect_delivery_concern(customer_text):
    """
    Identify common delivery-related phrases.

    This is a simple deterministic baseline, not an
    LLM-based intent classifier.
    """

    text = customer_text.lower()

    non_receipt_phrases = [
        "not received",
        "haven't received",
        "have not received",
        "hasn't arrived",
        "has not arrived",
        "not arrived",
        "never received",
    ]

    delay_phrases = [
        "delay",
        "delayed",
        "late",
        "overdue",
        "past the expected",
        "past delivery date",
        "not received",
        "haven't received",
        "have not received",
        "hasn't arrived",
        "has not arrived",
        "not arrived",
    ]

    reports_non_receipt = any(
        phrase in text for phrase in non_receipt_phrases
    )

    reports_delay = any(
        phrase in text for phrase in delay_phrases
    )

    return reports_non_receipt, reports_delay


def analyze_ticket(ticket_id: str):
    """
    Analyze an existing support ticket using its conversation,
    available order records, delivery information, and policies.

    This function only produces a recommendation.
    It does not modify the ticket or contact external services.
    """

    # 1. Retrieve the ticket
    ticket_result = get_ticket(ticket_id)

    if not ticket_result.get("success"):
        return {
            "success": False,
            "error": ticket_result.get(
                "error",
                "Unable to retrieve ticket.",
            ),
        }

    ticket = ticket_result["ticket"]

    # 2. Retrieve the conversation
    messages_result = get_ticket_messages(ticket_id)

    if not messages_result.get("success"):
        return {
            "success": False,
            "error": messages_result.get(
                "error",
                "Unable to retrieve conversation.",
            ),
        }

    messages = messages_result.get("messages", [])

    # 3. Collect customer statements
    customer_text = collect_customer_text(ticket, messages)

    # Normalize the ticket category before using it
    category = str(
        ticket.get("category", "")
    ).strip().lower()

    # 4. Retrieve order information when an order ID exists
    order_id = ticket.get("order_id")

    order = None
    delivery = None

    if order_id:
        order = get_order_details(order_id)
        delivery = check_delivery_status(order_id)

    # 5. Retrieve policies based on the ticket category

    policy_queries = {
        "delivery": "delivery shipment tracking delayed delivered package",
        "refund": "refund reimbursement money repayment",
        "return": "return exchange product send back",
        "cancellation": "cancel cancellation order",
        "damaged_item": "damaged broken defective incorrect product",
    }

    policy_query = policy_queries.get(category, "")

    if policy_query:
        retrieved_policies = search_support_policy(
            policy_query,
            max_results=3,
        )
    else:
        retrieved_policies = []

    # Restrict results to the policy applicable to this category
    expected_policy_ids = {
        "delivery": {"DELIVERY_001"},
        "refund": {"REFUND_001"},
        "return": {"RETURN_001"},
        "cancellation": {"CANCEL_001"},
        "damaged_item": {"DAMAGE_001"},
    }

    allowed_ids = expected_policy_ids.get(category, set())

    retrieved_policies = [
        policy
        for policy in retrieved_policies
        if policy["policy_id"] in allowed_ids
    ]

    # Only IDs actually returned by policy retrieval are passed
    # to the deterministic resolution engine
    retrieved_policy_ids = [
        policy["policy_id"]
        for policy in retrieved_policies
    ]

    
    # 6. Check whether the conversation conflicts with
    # the stored ticket category.

    mismatch_result = detect_category_mismatch(
        category,
        customer_text,
    )

    if mismatch_result["has_mismatch"]:

        detected_categories = mismatch_result[
            "detected_categories"
        ]

        detected_text = ", ".join(detected_categories)

        decision = build_general_decision(
            issue_type=IssueType.OTHER,
            customer_description=customer_text,
            order_status=(
                order.get("order_status")
                if order
                else None
            ),
            policy_references=[],
        )

        decision.evidence.append(
            f"The stored ticket category is '{category}', "
            f"but the conversation also indicates: "
            f"{detected_text}."
        )

        decision.missing_information.append(
            "Confirmation of the customer's primary issue "
            "because the conversation conflicts with the "
            "stored ticket category."
        )

        decision.recommended_action = (
            "Clarify the customer's primary concern before "
            "recommending a category-specific resolution. "
            "An authorized human reviewer should assess "
            "the conflicting information."
        )

        decision.human_review_required = True
        decision.confidence = ConfidenceLevel.LOW

    elif category == "delivery":

        reports_non_receipt, reports_delay = (
            detect_delivery_concern(customer_text)
        )

        if order is not None:
            order_status = order.get("order_status")
            actual_date = order.get("actual_delivery_date")
            estimated_date = order.get("estimated_delivery_date")
        else:
            order_status = None
            actual_date = None
            estimated_date = None

        decision = build_delivery_decision(
            order_status=order_status,
            actual_delivery_date=actual_date,
            estimated_delivery_date=estimated_date,
            customer_reports_non_receipt=reports_non_receipt,
            customer_reports_delay=reports_delay,
            delivery_estimate_passed=None,
            is_historical_data=True,
            policy_references=retrieved_policy_ids,
        )

    else:

        issue_type = classify_ticket_category(category)

        decision = build_general_decision(
            issue_type=issue_type,
            customer_description=(
                customer_text
                or ticket.get("description", "")
            ),
            order_status=(
                order.get("order_status")
                if order
                else None
            ),
            policy_references=retrieved_policy_ids,
        )


    # 7. Return the complete analysis result

    return {
        "success": True,
        "ticket": ticket,
        "messages": messages,
        "customer_text": customer_text,
        "order_found": order is not None,
        "order": order,
        "delivery": delivery,
        "retrieved_policies": retrieved_policies,
        "decision": decision,
    }
