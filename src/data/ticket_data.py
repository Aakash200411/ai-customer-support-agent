
import sqlite3
import uuid

from datetime import datetime, timezone
from pathlib import Path
from contextlib import contextmanager

# Project root: ai-customer-support-agent/
PROJECT_ROOT = Path(__file__).resolve().parents[2]

# Database location
DATABASE_PATH = PROJECT_ROOT / "data" / "support_tickets.db"

@contextmanager
def get_database_connection():
    """
    Create a SQLite connection, initialize required tables,
    enforce foreign keys, and manage the connection lifecycle.
    """

    DATABASE_PATH.parent.mkdir(parents=True, exist_ok=True)

    connection = sqlite3.connect(DATABASE_PATH)

    try:
        connection.execute("PRAGMA foreign_keys = ON")

        # Create the support tickets table.
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS support_tickets (
                ticket_id TEXT PRIMARY KEY,
                order_id TEXT,
                category TEXT NOT NULL,
                description TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'open',
                created_at TEXT NOT NULL
            )
            """
        )

        # Create the ticket messages table.
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS ticket_messages (
                message_id TEXT PRIMARY KEY,
                ticket_id TEXT NOT NULL,
                sender TEXT NOT NULL,
                message TEXT NOT NULL,
                created_at TEXT NOT NULL,
                FOREIGN KEY (ticket_id)
                    REFERENCES support_tickets(ticket_id)
            )
            """
        )

        yield connection
        connection.commit()

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()

def create_ticket(
    description: str,
    category: str,
    order_id: str | None = None,
):
    """
    Create and persist a support ticket in the local SQLite database.

    Validate inputs before attempting to write to the database.
    """

    # Validate description.
    if not isinstance(description, str):
        return {
            "success": False,
            "error": "Ticket description must be a string.",
        }

    description = description.strip()

    if not description:
        return {
            "success": False,
            "error": "Ticket description cannot be empty.",
        }

    # Validate category.
    if not isinstance(category, str):
        return {
            "success": False,
            "error": "Ticket category must be a string.",
        }

    category = category.strip().lower()

    allowed_categories = {
        "delivery",
        "refund",
        "return",
        "cancellation",
        "damaged_item",
        "payment",
        "other",
    }

    if category not in allowed_categories:
        return {
            "success": False,
            "error": (
                "Invalid category. Allowed categories are: "
                + ", ".join(sorted(allowed_categories))
            ),
        }

    # Validate optional order ID.
    if order_id is not None:
        if not isinstance(order_id, str):
            return {
                "success": False,
                "error": "Order ID must be a string or None.",
            }

        order_id = order_id.strip()

        # An empty order ID means no order is linked.
        if not order_id:
            order_id = None

    ticket_id = f"TKT-{uuid.uuid4().hex[:8].upper()}"

    created_at = datetime.now(timezone.utc).isoformat()

    with get_database_connection() as connection:
        connection.execute(
            """
            INSERT INTO support_tickets (
                ticket_id,
                order_id,
                category,
                description,
                status,
                created_at
            )
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                ticket_id,
                order_id,
                category,
                description,
                "open",
                created_at,
            ),
        )

    return {
        "success": True,
        "ticket_id": ticket_id,
        "order_id": order_id,
        "category": category,
        "status": "open",
        "created_at": created_at,
        "message": "Support ticket created and saved locally.",
    }


def get_ticket(ticket_id: str):
    """
    Retrieve an existing support ticket using its ticket ID.
    """

    if not isinstance(ticket_id, str):
        return {
            "success": False,
            "error": "Ticket ID must be a string.",
        }

    ticket_id = ticket_id.strip().upper()

    if not ticket_id:
        return {
            "success": False,
            "error": "Ticket ID cannot be empty.",
        }

    if not DATABASE_PATH.exists():
        return {
            "success": False,
            "error": "No support tickets have been created yet.",
        }

    with get_database_connection() as connection:
        connection.row_factory = sqlite3.Row

        row = connection.execute(
            """
            SELECT ticket_id, order_id, category,
                   description, status, created_at
            FROM support_tickets
            WHERE ticket_id = ?
            """,
            (ticket_id,),
        ).fetchone()

    if row is None:
        return {
            "success": False,
            "error": "Ticket not found.",
        }

    return {
        "success": True,
        "ticket": dict(row),
    }



def get_tickets_by_order_id(order_id: str):
    """
    Retrieve all support tickets associated with an order ID.
    """

    if not isinstance(order_id, str):
        return {
            "success": False,
            "error": "Order ID must be a string.",
        }

    order_id = order_id.strip()

    if not order_id:
        return {
            "success": False,
            "error": "Order ID cannot be empty.",
        }

    if not DATABASE_PATH.exists():
        return {
            "success": True,
            "tickets": [],
            "count": 0,
        }

    with get_database_connection() as connection:
        connection.row_factory = sqlite3.Row

        rows = connection.execute(
            """
            SELECT ticket_id, order_id, category,
                   description, status, created_at
            FROM support_tickets
            WHERE order_id = ?
            ORDER BY created_at DESC
            """,
            (order_id,),
        ).fetchall()

    tickets = [dict(row) for row in rows]

    return {
        "success": True,
        "tickets": tickets,
        "count": len(tickets),
    }



def update_ticket_status(ticket_id: str, new_status: str):
    """
    Update the status of an existing support ticket.

    Allowed lifecycle:
    open -> in_progress
    in_progress -> open or resolved
    resolved -> in_progress or closed
    closed -> no further transitions
    """

    if not isinstance(ticket_id, str):
        return {
            "success": False,
            "error": "Ticket ID must be a string.",
        }

    if not isinstance(new_status, str):
        return {
            "success": False,
            "error": "New status must be a string.",
        }

    ticket_id = ticket_id.strip().upper()
    new_status = new_status.strip().lower()

    if not ticket_id:
        return {
            "success": False,
            "error": "Ticket ID cannot be empty.",
        }

    if not new_status:
        return {
            "success": False,
            "error": "New status cannot be empty.",
        }

    allowed_statuses = {
        "open",
        "in_progress",
        "resolved",
        "closed",
    }

    if new_status not in allowed_statuses:
        return {
            "success": False,
            "error": (
                "Invalid status. Allowed statuses are: "
                + ", ".join(sorted(allowed_statuses))
            ),
        }

    if not DATABASE_PATH.exists():
        return {
            "success": False,
            "error": "No support tickets have been created yet.",
        }

    allowed_transitions = {
        "open": {"in_progress"},
        "in_progress": {"open", "resolved"},
        "resolved": {"in_progress", "closed"},
        "closed": set(),
    }

    with get_database_connection() as connection:
        connection.row_factory = sqlite3.Row

        row = connection.execute(
            """
            SELECT ticket_id, status
            FROM support_tickets
            WHERE ticket_id = ?
            """,
            (ticket_id,),
        ).fetchone()

        if row is None:
            return {
                "success": False,
                "error": "Ticket not found.",
            }

        current_status = row["status"]

        if new_status == current_status:
            return {
                "success": True,
                "ticket_id": ticket_id,
                "previous_status": current_status,
                "status": current_status,
                "message": "Ticket already has this status.",
            }

        if new_status not in allowed_transitions[current_status]:
            return {
                "success": False,
                "error": (
                    f"Cannot change ticket status from "
                    f"'{current_status}' to '{new_status}'."
                ),
            }

        connection.execute(
            """
            UPDATE support_tickets
            SET status = ?
            WHERE ticket_id = ?
            """,
            (new_status, ticket_id),
        )

        return {
            "success": True,
            "ticket_id": ticket_id,
            "previous_status": current_status,
            "status": new_status,
            "message": "Ticket status updated successfully.",
        }


def add_ticket_message(
    ticket_id: str,
    sender: str,
    message: str,
):
    """
    Add a conversation message to an existing support ticket.
    Validate all inputs before accessing the database.
    """

    # Validate ticket ID.
    if not isinstance(ticket_id, str):
        return {
            "success": False,
            "error": "Ticket ID must be a string.",
        }

    ticket_id = ticket_id.strip().upper()

    if not ticket_id:
        return {
            "success": False,
            "error": "Ticket ID cannot be empty.",
        }

    # Validate sender.
    if not isinstance(sender, str):
        return {
            "success": False,
            "error": "Sender must be a string.",
        }

    sender = sender.strip().lower()

    if sender not in {"customer", "agent"}:
        return {
            "success": False,
            "error": "Sender must be either 'customer' or 'agent'.",
        }

    # Validate message.
    if not isinstance(message, str):
        return {
            "success": False,
            "error": "Message must be a string.",
        }

    message = message.strip()

    if not message:
        return {
            "success": False,
            "error": "Message cannot be empty.",
        }

    if not DATABASE_PATH.exists():
        return {
            "success": False,
            "error": "No support tickets have been created yet.",
        }

    message_id = f"MSG-{uuid.uuid4().hex[:8].upper()}"
    created_at = datetime.now(timezone.utc).isoformat()

    with get_database_connection() as connection:
        ticket = connection.execute(
            """
            SELECT ticket_id
            FROM support_tickets
            WHERE ticket_id = ?
            """,
            (ticket_id,),
        ).fetchone()

        if ticket is None:
            return {
                "success": False,
                "error": "Ticket not found.",
            }

        connection.execute(
            """
            INSERT INTO ticket_messages (
                message_id,
                ticket_id,
                sender,
                message,
                created_at
            )
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                message_id,
                ticket_id,
                sender,
                message,
                created_at,
            ),
        )

    return {
        "success": True,
        "message_id": message_id,
        "ticket_id": ticket_id,
        "sender": sender,
        "message": message,
        "created_at": created_at,
        "result": "Message saved successfully.",
    }



def get_ticket_messages(ticket_id: str):
    """
    Retrieve all conversation messages for an existing ticket,
    ordered chronologically.
    """

    # Validate ticket ID.
    if not isinstance(ticket_id, str):
        return {
            "success": False,
            "error": "Ticket ID must be a string.",
        }

    ticket_id = ticket_id.strip().upper()

    if not ticket_id:
        return {
            "success": False,
            "error": "Ticket ID cannot be empty.",
        }

    if not DATABASE_PATH.exists():
        return {
            "success": False,
            "error": "No support tickets have been created yet.",
        }

    with get_database_connection() as connection:
        connection.row_factory = sqlite3.Row

        ticket = connection.execute(
            """
            SELECT ticket_id
            FROM support_tickets
            WHERE ticket_id = ?
            """,
            (ticket_id,),
        ).fetchone()

        if ticket is None:
            return {
                "success": False,
                "error": "Ticket not found.",
            }

        rows = connection.execute(
            """
            SELECT message_id, ticket_id, sender,
                   message, created_at
            FROM ticket_messages
            WHERE ticket_id = ?
            ORDER BY created_at ASC, rowid ASC
            """,
            (ticket_id,),
        ).fetchall()

    messages = [dict(row) for row in rows]

    return {
        "success": True,
        "ticket_id": ticket_id,
        "messages": messages,
        "count": len(messages),
    }
