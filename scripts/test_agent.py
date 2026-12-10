
import traceback
import uuid
from src.agent import agent


print("AI Customer Support Agent")
print("Type 'exit' to stop.\n")

previous_message_count = 0
thread_id = str(uuid.uuid4())

while True:

    user_input = input("You: ").strip()

    if user_input.lower() == "exit":
        print("Agent: Goodbye!")
        break

    if not user_input:
        continue

    try:
        result = agent.invoke(
            {"messages": [("user", user_input)]},
            config={
                "configurable": {
                    "thread_id": thread_id
                }
            }
        )

    except Exception as error:
        print("\nAgent: I'm temporarily unable to process that.")
        print("Please try again in a moment.")
        print("Technical error:", type(error).__name__)
        print("Details:", error)
        traceback.print_exc()
        print()
        continue

    new_messages = result["messages"][previous_message_count:]
    previous_message_count = len(result["messages"])

    print("\n--- TOOL CALLS REQUESTED ---")

    requested_tools = []

    for message in new_messages:
        for tool_call in getattr(message, "tool_calls", []):
            requested_tools.append(tool_call["name"])
            print("Tool:", tool_call["name"])
            print("Arguments:", tool_call["args"])

    if not requested_tools:
        print("No tools were requested.")

    print("\n--- TOOLS EXECUTED ---")

    executed_tools = []

    for message in new_messages:
        if getattr(message, "type", None) == "tool":
            executed_tools.append(message.name)
            print("Executed:", message.name)

    if not executed_tools:
        print("No tools were executed.")

    final_message = result["messages"][-1]
    content = final_message.content

    if isinstance(content, str):
        answer = content
    else:
        answer = "\n".join(
            block["text"]
            for block in content
            if isinstance(block, dict)
            and block.get("type") == "text"
        )

    print("\nAgent:", answer)
    print()
