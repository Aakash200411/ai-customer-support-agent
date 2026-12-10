
from langchain_core.messages import AIMessage
from langgraph.graph import StateGraph, START, MessagesState
from langgraph.checkpoint.memory import MemorySaver


def mock_assistant(state: MessagesState):
    last_message = state["messages"][-1]

    return {
        "messages": [
            AIMessage(
                content=f"I received: {last_message.content}"
            )
        ]
    }


def build_memory_test_graph():
    builder = StateGraph(MessagesState)

    builder.add_node("assistant", mock_assistant)
    builder.add_edge(START, "assistant")

    memory = MemorySaver()

    return builder.compile(checkpointer=memory)


def test_conversation_memory():
    graph = build_memory_test_graph()

    config = {
        "configurable": {
            "thread_id": "test_conversation_1"
        }
    }

    first_result = graph.invoke(
        {
            "messages": [
                ("user", "Hello")
            ]
        },
        config=config,
    )

    second_result = graph.invoke(
        {
            "messages": [
                ("user", "My order is delayed")
            ]
        },
        config=config,
    )

    assert len(first_result["messages"]) == 2
    assert len(second_result["messages"]) == 4
    assert second_result["messages"][0].content == "Hello"
    assert second_result["messages"][1].content == "I received: Hello"
    assert second_result["messages"][2].content == "My order is delayed"
    assert second_result["messages"][3].content == "I received: My order is delayed"

    print("Conversation memory passed!")


def test_separate_conversations():
    graph = build_memory_test_graph()

    config_one = {
        "configurable": {
            "thread_id": "customer_1"
        }
    }

    config_two = {
        "configurable": {
            "thread_id": "customer_2"
        }
    }

    graph.invoke(
        {"messages": [("user", "Hello from customer 1")]},
        config=config_one,
    )

    result = graph.invoke(
        {"messages": [("user", "Hello from customer 2")]},
        config=config_two,
    )

    assert len(result["messages"]) == 2

    print("Separate conversations passed!")


if __name__ == "__main__":
    test_conversation_memory()
    test_separate_conversations()

    print("All memory tests passed!")
