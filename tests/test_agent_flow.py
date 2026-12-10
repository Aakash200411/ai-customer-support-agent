
from langchain_core.messages import AIMessage, ToolMessage
from langgraph.graph import StateGraph, START, MessagesState
from langgraph.prebuilt import ToolNode, tools_condition

from src.agent_tools import TOOLS


def build_test_graph(user_input):
    def mock_assistant(state: MessagesState):
        messages = state["messages"]

        # If a tool has already returned its result,
        # produce a final response without calling Gemini.
        if any(isinstance(message, ToolMessage) for message in messages):
            return {
                "messages": [
                    AIMessage(content="Mock final answer: tool executed successfully.")
                ]
            }

        # Simulate the model choosing a tool.
        if "status" in user_input.lower():
            tool_name = "delivery_status_tool"
            tool_args = {
                "order_id": "e481f51cbdc54678b7cc49136f2d6af7"
            }

        elif "refund" in user_input.lower():
            tool_name = "policy_search_tool"
            tool_args = {"query": "refund"}

        elif "analyze ticket" in user_input.lower():
            tool_name = "analyze_ticket_tool"
            tool_args = {
                "ticket_id": "TKT-57477631"
            }

        else:
            return {
                "messages": [
                    AIMessage(content="Mock answer: no tool needed.")
                ]
            }

        return {
            "messages": [
                AIMessage(
                    content="",
                    tool_calls=[
                        {
                            "name": tool_name,
                            "args": tool_args,
                            "id": "test_tool_call_1",
                            "type": "tool_call",
                        }
                    ],
                )
            ]
        }

    builder = StateGraph(MessagesState)

    builder.add_node("assistant", mock_assistant)
    builder.add_node("tools", ToolNode(TOOLS))

    builder.add_edge(START, "assistant")
    builder.add_conditional_edges("assistant", tools_condition)
    builder.add_edge("tools", "assistant")

    return builder.compile()

def build_sequential_test_graph():

    def mock_assistant(state: MessagesState):
        messages = state["messages"]

        tool_messages = [
            message
            for message in messages
            if isinstance(message, ToolMessage)
        ]

        # First decision: check delivery status.
        if len(tool_messages) == 0:
            return {
                "messages": [
                    AIMessage(
                        content="",
                        tool_calls=[
                            {
                                "name": "delivery_status_tool",
                                "args": {
                                    "order_id": "e481f51cbdc54678b7cc49136f2d6af7"
                                },
                                "id": "sequential_call_1",
                                "type": "tool_call",
                            }
                        ],
                    )
                ]
            }

        # Second decision: search delivery policy.
        if tool_messages[-1].name == "delivery_status_tool":
            return {
                "messages": [
                    AIMessage(
                        content="",
                        tool_calls=[
                            {
                                "name": "policy_search_tool",
                                "args": {"query": "delivery"},
                                "id": "sequential_call_2",
                                "type": "tool_call",
                            }
                        ],
                    )
                ]
            }

        # Both tools have executed. Produce the final answer.
        if tool_messages[-1].name == "policy_search_tool":
            return {
                "messages": [
                    AIMessage(
                        content="Mock final answer: delivery and policy information retrieved."
                    )
                ]
            }

        raise AssertionError("Unexpected tool execution order.")

    builder = StateGraph(MessagesState)

    builder.add_node("assistant", mock_assistant)
    builder.add_node("tools", ToolNode(TOOLS))

    builder.add_edge(START, "assistant")
    builder.add_conditional_edges("assistant", tools_condition)
    builder.add_edge("tools", "assistant")

    return builder.compile()

def test_no_tool_required():
    graph = build_test_graph(
        "Hello, how are you?"
    )

    result = graph.invoke(
        {
            "messages": [
                ("user", "Hello, how are you?")
            ]
        }
    )

    messages = result["messages"]

    tool_messages = [
        message
        for message in messages
        if isinstance(message, ToolMessage)
    ]

    assert len(tool_messages) == 0
    assert messages[-1].content == "Mock answer: no tool needed."

    print("No-tool flow passed!")

def test_status_tool_flow():
    graph = build_test_graph(
        "What is the status of my order?"
    )

    result = graph.invoke(
        {
            "messages": [
                ("user", "What is the status of my order?")
            ]
        }
    )

    messages = result["messages"]

    tool_messages = [
        message
        for message in messages
        if isinstance(message, ToolMessage)
    ]

    assert len(tool_messages) == 1
    assert tool_messages[0].name == "delivery_status_tool"

    print("Status tool flow passed!")


def test_policy_tool_flow():
    graph = build_test_graph(
        "Can I get a refund?"
    )

    result = graph.invoke(
        {
            "messages": [
                ("user", "Can I get a refund?")
            ]
        }
    )

    messages = result["messages"]

    tool_messages = [
        message
        for message in messages
        if isinstance(message, ToolMessage)
    ]

    assert len(tool_messages) == 1
    assert tool_messages[0].name == "policy_search_tool"

    print("Policy tool flow passed!")

def test_ticket_analysis_tool_flow():
    graph = build_test_graph(
        "Please analyze ticket TKT-57477631"
    )

    result = graph.invoke(
        {
            "messages": [
                ("user", "Please analyze ticket TKT-57477631")
            ]
        }
    )

    messages = result["messages"]

    tool_messages = [
        message
        for message in messages
        if isinstance(message, ToolMessage)
    ]

    assert len(tool_messages) == 1
    assert tool_messages[0].name == "analyze_ticket_tool"
    assert len(tool_messages) == 1
    assert messages[-1].content == (
        "Mock final answer: tool executed successfully."
    )

    print("Ticket analysis tool flow passed!")

def test_sequential_tool_execution():

    graph = build_sequential_test_graph()

    result = graph.invoke(
        {
            "messages": [
                (
                    "user",
                    "Check my order delivery status and find the relevant delivery policy."
                )
            ]
        }
    )

    messages = result["messages"]

    tool_messages = [
        message
        for message in messages
        if isinstance(message, ToolMessage)
    ]

    assert len(tool_messages) == 2

    assert tool_messages[0].name == "delivery_status_tool"
    assert tool_messages[1].name == "policy_search_tool"

    assert messages[-1].content == (
        "Mock final answer: delivery and policy information retrieved."
    )

    print("Sequential tool execution test passed!")

if __name__ == "__main__":
    test_no_tool_required()
    test_status_tool_flow()
    test_policy_tool_flow()
    test_ticket_analysis_tool_flow()

    print("All local agent-flow tests passed!")
