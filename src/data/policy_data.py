
from pathlib import Path
import json
import re


# --------------------------------------------------
# 1. Locate the policy file
# --------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parents[2]

POLICY_FILE = (
    PROJECT_ROOT
    / "data"
    / "policies"
    / "demo_support_policies.json"
)


# --------------------------------------------------
# 2. Load policies
# --------------------------------------------------

def load_policies():
    """
    Load the demo support policies from JSON.
    """

    if not POLICY_FILE.exists():
        raise FileNotFoundError(
            f"Policy file not found: {POLICY_FILE}"
        )

    with open(POLICY_FILE, "r", encoding="utf-8") as file:
        policies = json.load(file)

    return policies


POLICIES = load_policies()


# --------------------------------------------------
# 3. Prepare query text
# --------------------------------------------------
# --------------------------------------------------
# 3. Normalize query text
# --------------------------------------------------

def normalize_text(text):
    text = str(text).lower()

    text = re.sub(
        r"[^a-z0-9\s]",
        " ",
        text
    )

    return set(text.split())


# --------------------------------------------------
# 4. Define policy keywords
# --------------------------------------------------

POLICY_KEYWORDS = {
    "DELIVERY_001": {
        "delivery",
        "deliver",
        "delivered",
        "tracking",
        "track",
        "shipment",
        "shipping",
        "status",
        "where",
        "arrive",
        "arrival",
        "late",
        "delay",
        "delayed",
        "parcel",
        "package",
    },

    "CANCEL_001": {
        "cancel",
        "canceled",
        "cancelled",
        "cancellation",
        "stop",
        "terminate",
    },

    "REFUND_001": {
        "refund",
        "refunds",
        "money",
        "reimbursement",
        "reimburse",
        "repayment",
    },

    "RETURN_001": {
        "return",
        "returns",
        "send",
        "back",
        "exchange",
    },

    "DAMAGE_001": {
        "damaged",
        "damage",
        "broken",
        "defective",
        "incorrect",
        "wrong",
        "faulty",
    },
}


# --------------------------------------------------
# 5. Search support policies
# --------------------------------------------------

def search_support_policy(query: str, max_results: int = 3):
    """
    Search demo support policies using curated keywords.

    Returns relevant policy records ranked by score.
    """

    query_words = normalize_text(query)

    if not query_words:
        return []

    results = []

    for policy in POLICIES:

        policy_id = policy["policy_id"]

        keywords = POLICY_KEYWORDS.get(
            policy_id,
            set()
        )

        # Count matching policy keywords
        matched_keywords = query_words.intersection(
            keywords
        )

        score = len(matched_keywords)

        # Add extra weight for direct topic matches
        topic_words = normalize_text(
            policy["topic"]
        )

        title_words = normalize_text(
            policy["title"]
        )

        if query_words.intersection(topic_words):
            score += 2

        if query_words.intersection(title_words):
            score += 1

        # Only return policies with meaningful matches
        if score > 0:
            results.append({
                "policy_id": policy["policy_id"],
                "topic": policy["topic"],
                "title": policy["title"],
                "content": policy["content"],
                "demo_policy": policy["demo_policy"],
                "score": score,
            })

    results.sort(
        key=lambda item: item["score"],
        reverse=True
    )

    return results[:max_results]
