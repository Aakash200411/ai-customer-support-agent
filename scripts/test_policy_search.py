
from pprint import pprint

from src.data.policy_data import search_support_policy


def main():
    test_queries = [
        "Can I get a refund for my order?",
        "I want to cancel my order",
        "My product arrived damaged",
        "Where is my delivery?",
        "I want to return an item",
        "What is the weather today?",
    ]

    for query in test_queries:
        print("\n" + "=" * 60)
        print(f"Customer query: {query}")
        print("=" * 60)

        results = search_support_policy(query)

        if not results:
            print("No matching policy found.")
        else:
            pprint(results)


if __name__ == "__main__":
    main()
