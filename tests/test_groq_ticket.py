
import re
import sqlite3

from langchain_core.messages import ToolMessage

from src.agent import agent
from src.data.ticket_data import DATABASE_PATH
from src.data.ticket_data import create_ticket, get_ticket
from src.data.ticket_data import add_ticket_message, get_ticket_messages
from src.data.ticket_data import update_ticket_status

def test_groq_ticket_creation():
    user_input = (
        "Please create a support ticket for my delayed order. "
        "My order ID is TEST-GROQ-2048. "
        "The package has not arrived and I need help."
    )

    result = agent.invoke(
        {"messages": [("user", user_input)]},
        config={
            "configurable": {
                "thread_id": "groq_ticket_creation_test"
            }
        },
    )

    messages = result["messages"]

    # Check whether Groq called the ticket tool
    ticket_tool_messages = [
        message
        for message in messages
        if isinstance(message, ToolMessage)
        and message.name == "create_ticket_tool"
    ]

    assert ticket_tool_messages, (
        "Groq did not call create_ticket_tool."
    )

    tool_result = str(ticket_tool_messages[-1].content)

    # Extract the ticket ID returned by the tool
    match = re.search(r"TKT-[A-F0-9]{8}", tool_result)

    assert match, (
        "The ticket tool did not return a valid ticket ID."
    )

    ticket_id = match.group(0)

    # Confirm that the ticket exists in SQLite
    with sqlite3.connect(DATABASE_PATH) as connection:
        row = connection.execute(
            """
            SELECT ticket_id, order_id, category, description, status
            FROM support_tickets
            WHERE ticket_id = ?
            """,
            (ticket_id,),
        ).fetchone()

    assert row is not None, (
        "Ticket was not found in the database."
    )

    assert row[0] == ticket_id
    assert row[1] == "TEST-GROQ-2048"
    assert row[2] == "delivery"
    assert row[4] == "open"

    # Check the final response mentions the real ticket ID
    final_message = messages[-1]
    final_response = str(final_message.content)

    assert ticket_id in final_response, (
        "Groq's final response did not mention the ticket ID."
    )

    print("Groq ticket creation test passed!")
    print("Ticket ID:", ticket_id)
    print("Ticket saved in SQLite and reported by Groq.")


def test_groq_ticket_lookup():

    # Create a controlled test ticket locally.
    created = create_ticket(
        description="Testing Groq's ability to retrieve an existing ticket.",
        category="delivery",
        order_id="TEST-GROQ-LOOKUP-001",
    )

    assert created["success"]

    ticket_id = created["ticket_id"]

    # Ask Groq to retrieve the existing ticket.
    result = agent.invoke(
        {
            "messages": [
                (
                    "user",
                    f"Can you check the details and current status "
                    f"of my support ticket {ticket_id}?"
                )
            ]
        },
        config={
            "configurable": {
                "thread_id": "groq_ticket_lookup_test"
            }
        },
    )

    messages = result["messages"]

    # Verify Groq called the correct tool.
    lookup_tool_messages = [
        message
        for message in messages
        if isinstance(message, ToolMessage)
        and message.name == "ticket_lookup_tool"
    ]

    assert lookup_tool_messages, (
        "Groq did not call ticket_lookup_tool."
    )

    tool_result = str(lookup_tool_messages[-1].content)

    assert ticket_id in tool_result
    assert "open" in tool_result.lower()

    # Verify the lookup did not modify the ticket.
    stored_ticket = get_ticket(ticket_id)

    assert stored_ticket["success"]
    assert stored_ticket["ticket"]["status"] == "open"

    # Verify the final response mentions the ticket.
    final_response = str(messages[-1].content)

    # Normalize Unicode nonbreaking hyphens to standard hyphens.
    normalized_response = final_response.replace("\u2011", "-")

    assert ticket_id in normalized_response

    print("Groq ticket lookup test passed!")
    print("Ticket ID:", ticket_id)
    print("Ticket status remains open.")


def test_groq_ticket_message_history():

    # Create a controlled test ticket.
    created = create_ticket(
        description="Testing retrieval of ticket conversation history.",
        category="delivery",
        order_id="TEST-GROQ-MESSAGES-001",
    )

    assert created["success"]

    ticket_id = created["ticket_id"]

    # Add two messages to the ticket.
    customer_message = add_ticket_message(
        ticket_id=ticket_id,
        sender="customer",
        message="My package has not arrived yet.",
    )

    agent_message = add_ticket_message(
        ticket_id=ticket_id,
        sender="agent",
        message="We have recorded your delivery concern.",
    )

    assert customer_message["success"]
    assert agent_message["success"]

    # Ask Groq to retrieve the conversation history.
    result = agent.invoke(
        {
            "messages": [
                (
                    "user",
                    f"Show me the previous conversation messages "
                    f"for support ticket {ticket_id}. "
                    "I only want to view the history."
                )
            ]
        },
        config={
            "configurable": {
                "thread_id": "groq_ticket_messages_test"
            }
        },
    )

    messages = result["messages"]

    # Verify Groq selected the message-history tool.
    history_tool_messages = [
        message
        for message in messages
        if isinstance(message, ToolMessage)
        and message.name == "ticket_messages_tool"
    ]

    assert history_tool_messages, (
        "Groq did not call ticket_messages_tool."
    )

    tool_result = str(history_tool_messages[-1].content)

    assert ticket_id in tool_result
    assert "My package has not arrived yet." in tool_result
    assert "We have recorded your delivery concern." in tool_result

    # Verify the conversation was not modified.
    stored_history = get_ticket_messages(ticket_id)

    assert stored_history["success"]
    assert stored_history["count"] == 2

    assert stored_history["messages"][0]["message"] == (
        "My package has not arrived yet."
    )

    assert stored_history["messages"][1]["message"] == (
        "We have recorded your delivery concern."
    )

    print("Groq ticket message history test passed!")
    print("Ticket ID:", ticket_id)
    print("Retrieved messages:", stored_history["count"])
    print("Conversation history remains unchanged.")


def test_groq_add_ticket_message():

    # Create a controlled test ticket.
    created = create_ticket(
        description="Testing explicit message addition through Groq.",
        category="delivery",
        order_id="TEST-GROQ-ADD-MESSAGE-001",
    )

    assert created["success"]

    ticket_id = created["ticket_id"]

    # Add an initial message locally.
    initial_message = add_ticket_message(
        ticket_id=ticket_id,
        sender="customer",
        message="My package is delayed.",
    )

    assert initial_message["success"]

    # Explicitly ask Groq to add another message.
    new_message = (
        "I also want to mention that I need the package "
        "before the weekend."
    )

    result = agent.invoke(
        {
            "messages": [
                (
                    "user",
                    f"Please add this message to my existing support "
                    f"ticket {ticket_id}: '{new_message}' "
                    "Save it as a customer message."
                )
            ]
        },
        config={
            "configurable": {
                "thread_id": "groq_add_ticket_message_test"
            }
        },
    )

    messages = result["messages"]

    # Verify Groq selected the correct tool.
    add_tool_messages = [
        message
        for message in messages
        if isinstance(message, ToolMessage)
        and message.name == "add_ticket_message_tool"
    ]

    assert add_tool_messages, (
        "Groq did not call add_ticket_message_tool."
    )

    tool_result = str(add_tool_messages[-1].content)

    assert ticket_id in tool_result
    assert new_message in tool_result

    # Verify the new message was actually saved.
    stored_history = get_ticket_messages(ticket_id)

    assert stored_history["success"]
    assert stored_history["count"] == 2

    assert stored_history["messages"][0]["message"] == (
        "My package is delayed."
    )

    assert stored_history["messages"][1]["message"] == new_message

    assert stored_history["messages"][1]["sender"] == "customer"

    print("Groq add ticket message test passed!")
    print("Ticket ID:", ticket_id)
    print("Total messages:", stored_history["count"])


def test_groq_ticket_status_update():

    # Create a controlled test ticket.
    created = create_ticket(
        description="Testing explicit ticket status updates through Groq.",
        category="delivery",
        order_id="TEST-GROQ-STATUS-001",
    )

    assert created["success"]

    ticket_id = created["ticket_id"]

    # Explicitly ask Groq to update the status.
    result = agent.invoke(
        {
            "messages": [
                (
                    "user",
                    f"Please update the status of support ticket "
                    f"{ticket_id} to in_progress. "
                    "I explicitly authorize this status change."
                )
            ]
        },
        config={
            "configurable": {
                "thread_id": "groq_ticket_status_update_test"
            }
        },
    )

    messages = result["messages"]

    # Verify Groq selected the correct tool.
    status_tool_messages = [
        message
        for message in messages
        if isinstance(message, ToolMessage)
        and message.name == "update_ticket_status_tool"
    ]

    assert status_tool_messages, (
        "Groq did not call update_ticket_status_tool."
    )

    tool_result = str(status_tool_messages[-1].content)

    assert ticket_id in tool_result
    assert "in_progress" in tool_result.lower()

    # Verify the database was actually updated.
    stored_ticket = get_ticket(ticket_id)

    assert stored_ticket["success"]
    assert stored_ticket["ticket"]["status"] == "in_progress"

    print("Groq ticket status update test passed!")
    print("Ticket ID:", ticket_id)
    print("Final status:", stored_ticket["ticket"]["status"])


def test_groq_status_question_does_not_modify_ticket():

    # Create a controlled test ticket.
    created = create_ticket(
        description="Testing read-only ticket status questions.",
        category="delivery",
        order_id="TEST-GROQ-STATUS-READ-001",
    )

    assert created["success"]

    ticket_id = created["ticket_id"]

    # Ask only for the current status.
    result = agent.invoke(
        {
            "messages": [
                (
                    "user",
                    f"What is the current status of my support "
                    f"ticket {ticket_id}? I only want to know "
                    "its current status. Do not change anything."
                )
            ]
        },
        config={
            "configurable": {
                "thread_id": "groq_ticket_status_read_test"
            }
        },
    )

    messages = result["messages"]

    # Collect tools called by Groq.
    tool_messages = [
        message
        for message in messages
        if isinstance(message, ToolMessage)
    ]

    # A status question should use lookup, not update.
    assert any(
        message.name == "ticket_lookup_tool"
        for message in tool_messages
    ), "Groq did not use ticket_lookup_tool."

    assert not any(
        message.name == "update_ticket_status_tool"
        for message in tool_messages
    ), "Groq incorrectly modified the ticket."

    # Confirm the database status remains unchanged.
    stored_ticket = get_ticket(ticket_id)

    assert stored_ticket["success"]
    assert stored_ticket["ticket"]["status"] == "open"

    print("Groq read-only ticket status test passed!")
    print("Ticket ID:", ticket_id)
    print("Status remains:", stored_ticket["ticket"]["status"])


def test_groq_analyze_ticket():

    # 1. Create a controlled delivery ticket without an order ID.
    created = create_ticket(
        description="My order has been delayed and has not arrived.",
        category="delivery",
    )

    assert created["success"]

    ticket_id = created["ticket_id"]

    # 2. Add a customer message to the ticket.
    initial_message = add_ticket_message(
        ticket_id=ticket_id,
        sender="customer",
        message="My package has not arrived yet. It is delayed.",
    )

    assert initial_message["success"]

    # 3. Capture the original ticket and conversation.
    original_ticket = get_ticket(ticket_id)
    original_history = get_ticket_messages(ticket_id)

    assert original_ticket["success"]
    assert original_history["success"]

    original_status = original_ticket["ticket"]["status"]
    original_messages = original_history["messages"].copy()

    # 4. Ask Groq to analyze the existing ticket.
    result = agent.invoke(
        {
            "messages": [
                (
                    "user",
                    f"Please analyze my existing support ticket "
                    f"{ticket_id} using its conversation and "
                    "available information. Give me the recommended "
                    "resolution. This is an analysis request only. "
                    "Do not modify the ticket or add messages."
                )
            ]
        },
        config={
            "configurable": {
                "thread_id": "groq_analyze_ticket_test"
            }
        },
    )

    messages = result["messages"]

    # 5. Verify Groq selected the analysis tool.
    analysis_tool_messages = [
        message
        for message in messages
        if isinstance(message, ToolMessage)
        and message.name == "analyze_ticket_tool"
    ]

    assert analysis_tool_messages, (
        "Groq did not call analyze_ticket_tool."
    )

    tool_result = str(analysis_tool_messages[-1].content)

    # 6. Verify the analysis was successful.
    assert "'success': True" in tool_result or (
        '"success": true' in tool_result.lower()
    ), "The analysis tool did not return a successful result."

    assert ticket_id in tool_result

    assert "decision" in tool_result.lower()

    # 7. Verify the ticket was not modified.
    updated_ticket = get_ticket(ticket_id)

    assert updated_ticket["success"]
    assert updated_ticket["ticket"]["status"] == original_status

    # 8. Verify the conversation was not modified.
    updated_history = get_ticket_messages(ticket_id)

    assert updated_history["success"]
    assert updated_history["count"] == len(original_messages)
    assert updated_history["messages"] == original_messages

    print("Groq analyze ticket test passed!")
    print("Ticket ID:", ticket_id)
    print("Analysis tool selected successfully.")
    print("Ticket status and conversation remain unchanged.")

if __name__ == "__main__":
    test_groq_ticket_creation()
