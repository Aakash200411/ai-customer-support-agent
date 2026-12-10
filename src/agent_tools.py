
from langchain_core.tools import tool

from src.data.olist_data import (
    get_order_details,
    check_delivery_status,
    get_customer_history,
)

from src.data.policy_data import search_support_policy
from src.data.ticket_data import (
    create_ticket,
    get_ticket,
    get_tickets_by_order_id,
    update_ticket_status,
    add_ticket_message,
    get_ticket_messages,
)

from src.resolution.service import analyze_ticket

@tool
def order_details_tool(order_id: str):
    """
    Retrieve the details of an order using its order ID.

    Use this when the customer asks about order information,
    items purchased, payment details, or order status.
    """
    return get_order_details(order_id)


@tool
def delivery_status_tool(order_id: str):
    """
    Check the delivery status of an order using its order ID.

    Use this when the customer asks whether an order was delivered,
    when it was delivered, or whether it arrived late or early.

    This tool uses historical dataset information.
    It does not provide live parcel tracking.
    """
    return check_delivery_status(order_id)


@tool
def customer_history_tool(order_id: str):
    """
    Retrieve a customer's previous orders using a known order ID.

    Use this when the customer asks about previous orders,
    order history, or their past purchases.
    """
    return get_customer_history(order_id)


@tool
def policy_search_tool(query: str):
    """
    Search the available demo support policies.

    Use this when the customer asks about refunds, cancellations,
    returns, damaged items, or delivery policies.

    These are demo policies and do not represent verified
    real-world company policies.
    """
    return search_support_policy(query)


@tool
def create_ticket_tool(
    description: str,
    category: str,
    order_id: str = "",
):
    """
    Create a support ticket and save it to the local ticket database.

    Use this only when the customer explicitly asks to create,
    open, or raise a support ticket.

    Do not create a ticket merely because the customer asks a
    question or requests information.

    The ticket is stored locally in this demo application.
    It is not sent to an external support team.
    """
    return create_ticket(
        description=description,
        category=category,
        order_id=order_id.strip() or None,
    )


@tool
def ticket_lookup_tool(ticket_id: str):
    """
    Retrieve an existing support ticket using its ticket ID.

    Use this when the customer asks about the status or details
    of a previously created support ticket.

    Do not create or modify tickets with this tool.
    """
    return get_ticket(ticket_id)


@tool
def ticket_list_tool(order_id: str):
    """
    Retrieve all support tickets associated with an order ID.

    Use this when the customer asks to see their support tickets
    for a specific order.

    Do not create or modify tickets with this tool.
    """
    return get_tickets_by_order_id(order_id)


@tool
def update_ticket_status_tool(ticket_id: str, new_status: str):
    """
    Update the status of an existing support ticket.

    Use this only when the customer explicitly asks to
    update, change, resolve, or close a ticket.

    Valid statuses:
    open, in_progress, resolved, closed.

    This updates the local demo ticket database only.
    It does not notify an external support team.
    """
    return update_ticket_status(
        ticket_id=ticket_id,
        new_status=new_status,
    )


@tool
def add_ticket_message_tool(
    ticket_id: str,
    sender: str,
    message: str,
):
    """
    Add a conversation message to an existing support ticket.

    Use this when the customer explicitly wants to add a message
    or additional information to an existing ticket.

    Sender must be customer or agent.
    Messages are stored in the local demo database.
    """
    return add_ticket_message(
        ticket_id=ticket_id,
        sender=sender,
        message=message,
    )


@tool
def ticket_messages_tool(ticket_id: str):
    """
    Retrieve the conversation history of an existing support ticket.

    Use this when the customer asks to view previous messages
    or conversation history associated with a ticket.

    This tool only retrieves messages. It does not modify tickets.
    """
    return get_ticket_messages(ticket_id)

@tool
def analyze_ticket_tool(ticket_id: str):
    """
    Analyze an existing support ticket and recommend
    a resolution using its conversation, order data,
    delivery information, and applicable support policies.

    This tool only generates a recommendation.
    It does not modify the ticket or contact external services.
    """

    result = analyze_ticket(ticket_id)

    if not result.get("success"):
        return result

    decision = result["decision"]

    return {
        "success": True,
        "ticket": result["ticket"],
        "customer_text": result["customer_text"],
        "order_found": result["order_found"],
        "order": result["order"],
        "delivery": result["delivery"],
        "retrieved_policies": result["retrieved_policies"],
        "decision": decision.model_dump(mode="json"),
    }

# All tools available to the agent
TOOLS = [
    order_details_tool,
    delivery_status_tool,
    customer_history_tool,
    policy_search_tool,
    create_ticket_tool,
    ticket_lookup_tool,
    ticket_list_tool,
    update_ticket_status_tool,
    add_ticket_message_tool,
    ticket_messages_tool,
    analyze_ticket_tool,
]
