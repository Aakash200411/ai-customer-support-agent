
from src.resolution.service import analyze_ticket


def test_analyze_existing_delivery_ticket():

    result = analyze_ticket("TKT-57477631")

    assert result["success"] is True

    assert result["ticket"]["ticket_id"] == "TKT-57477631"

    assert result["order_found"] is True

    assert result["decision"].policy_references == ["DELIVERY_001"]

    assert result["decision"] is not None

    print("\nTicket:", result["ticket"]["ticket_id"])
    print("Order found:", result["order_found"])

    print("\nCustomer concern:")
    print(result["customer_text"])

    print("\nRetrieved policies:")
    for policy in result["retrieved_policies"]:
        print("-", policy["policy_id"], ":", policy["title"])

    print("\nStructured resolution decision:")
    print(result["decision"].model_dump_json(indent=2))

    print("\nTicket resolution service test passed!")


if __name__ == "__main__":
    test_analyze_existing_delivery_ticket()
