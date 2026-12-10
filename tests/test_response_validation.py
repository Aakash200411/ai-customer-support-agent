
from src.agent import contains_unsupported_external_promise


def test_unsupported_promises():
    examples = [
        "You can open a support ticket so we can document the issue and forward it to the appropriate team for further investigation.",
        "We will forward your issue to our team.",
        "We will escalate your ticket.",
        "Your ticket will be forwarded to the support team.",
        "A support representative will investigate your case.",
        "We'll arrange a human review.",
    ]

    for response in examples:
        assert contains_unsupported_external_promise(response), response

    print("Unsupported promise tests passed!")


def test_safe_responses():
    examples = [
        "Your historical order record shows delivered.",
        "This application cannot arrange a human investigation.",
        "You can create a ticket in our local demo database.",
        "A human investigation may be appropriate, but this application cannot arrange one.",
    ]

    for response in examples:
        assert not contains_unsupported_external_promise(response), response

    print("Safe response tests passed!")


if __name__ == "__main__":
    test_unsupported_promises()
    test_safe_responses()
    print("All response validation tests passed!")
