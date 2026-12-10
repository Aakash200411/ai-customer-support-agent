
from langchain_core.messages import ToolMessage

from src.agent import agent


ORDER_ID = "e481f51cbdc54678b7cc49136f2d6af7"


def invoke_agent(user_input, thread_id):
    return agent.invoke(
        {"messages": [("user", user_input)]},
        config={
            "configurable": {
                "thread_id": thread_id
            }
        },
    )


def test_groq_delivery_tool():
    result = invoke_agent(
        f"What is the delivery status of order {ORDER_ID}?",
        "groq_test_delivery",
    )

    tool_messages = [
        message
        for message in result["messages"]
        if isinstance(message, ToolMessage)
    ]

    assert any(
        message.name == "delivery_status_tool"
        for message in tool_messages
    )

    print("Groq delivery tool test passed!")


def test_groq_policy_tool():
    result = invoke_agent(
        "What does the demo support policy say about refunds?",
        "groq_test_policy",
    )

    tool_messages = [
        message
        for message in result["messages"]
        if isinstance(message, ToolMessage)
    ]

    assert any(
        message.name == "policy_search_tool"
        for message in tool_messages
    )

    print("Groq policy tool test passed!")


def test_groq_conversation_memory():
    thread_id = "groq_test_memory"

    invoke_agent(
        f"My order ID is {ORDER_ID}. Remember it for this conversation.",
        thread_id,
    )

    result = invoke_agent(
        "What is the delivery status of that order?",
        thread_id,
    )

    tool_messages = [
        message
        for message in result["messages"]
        if isinstance(message, ToolMessage)
    ]

    assert any(
        message.name == "delivery_status_tool"
        for message in tool_messages
    )

    print("Groq conversation memory test passed!")


def test_groq_thread_isolation():
    thread_one = "groq_customer_one"
    thread_two = "groq_customer_two"

    invoke_agent(
        f"My order ID is {ORDER_ID}. Remember it for this conversation.",
        thread_one,
    )

    result = invoke_agent(
        "What is the delivery status of my order?",
        thread_two,
    )

    tool_messages = [
        message
        for message in result["messages"]
        if isinstance(message, ToolMessage)
    ]

    assert not any(
        message.name == "delivery_status_tool"
        for message in tool_messages
    )

    print("Groq thread isolation test passed!")


if __name__ == "__main__":
    test_groq_delivery_tool()
    test_groq_policy_tool()
    test_groq_conversation_memory()
    test_groq_thread_isolation()

    print("All Groq integration tests passed!")
