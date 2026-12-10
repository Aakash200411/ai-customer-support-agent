
from uuid import uuid4

from src.agent import agent


order_id = "e481f51cbdc54678b7cc49136f2d6af7"

config = {
    "configurable": {
        "thread_id": f"inspect-{uuid4().hex}"
    }
}

result = agent.invoke(
    {
        "messages": [
            (
                "user",
                f"What is the status of order {order_id}?"
            )
        ]
    },
    config=config,
)

for message in result["messages"]:
    print("\n" + "=" * 60)
    print("Message type:", type(message).__name__)

    if hasattr(message, "tool_calls") and message.tool_calls:
        print("Tool calls:")
        for tool_call in message.tool_calls:
            print(tool_call)

    if hasattr(message, "name") and message.name:
        print("Tool name:", message.name)

    print("Content:", message.content)
