
from enum import Enum
from pydantic import BaseModel, Field, ConfigDict


class IssueType(str, Enum):
    DELIVERY_DELAY = "delivery_delay"
    NON_RECEIPT_AFTER_DELIVERED = "non_receipt_after_marked_delivered"
    REFUND_REQUEST = "refund_request"
    RETURN_REQUEST = "return_request"
    CANCELLATION = "cancellation"
    DAMAGED_ITEM = "damaged_item"
    PAYMENT_ISSUE = "payment_issue"
    OTHER = "other"


class ConfidenceLevel(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


class ResolutionDecision(BaseModel):
    """
    Structured representation of a customer support resolution decision.
    This model records recommendations; it does not execute them.
    """

    model_config = ConfigDict(
        extra="forbid",
        str_strip_whitespace=True,
    )

    issue_type: IssueType = Field(
        description="The primary issue identified from the ticket."
    )

    evidence: list[str] = Field(
        default_factory=list,
        description="Facts supported by retrieved ticket, order, or policy data."
    )

    missing_information: list[str] = Field(
        default_factory=list,
        description="Information needed to investigate or resolve the issue."
    )

    recommended_action: str = Field(
        min_length=1,
        description="The recommended next step based on available evidence."
    )

    human_review_required: bool = Field(
        description="Whether an authorized human reviewer is needed."
    )

    confidence: ConfidenceLevel = Field(
        description="Qualitative confidence in the assessment, not a probability."
    )

    policy_references: list[str] = Field(
        default_factory=list,
        description="IDs of relevant support policies retrieved by the system."
    )
