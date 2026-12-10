
from src.agent_tools import TOOLS


print("Available tools:\n")

for tool in TOOLS:
    print(f"Tool name: {tool.name}")
    print(f"Description: {tool.description}")
    print("-" * 60)


# Test the delivery tool directly
delivery_tool = TOOLS[1]

result = delivery_tool.invoke({
    "order_id": "e481f51cbdc54678b7cc49136f2d6af7"
})

print("\nDelivery tool result:")
print(result)
