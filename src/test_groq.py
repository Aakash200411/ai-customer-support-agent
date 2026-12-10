
from dotenv import load_dotenv
from langchain_groq import ChatGroq

load_dotenv()

llm = ChatGroq(
    model="openai/gpt-oss-20b",
    temperature=0,
    max_retries=1,
)

print("Sending request to Groq...")

response = llm.invoke(
    "Reply with: Groq connection successful."
)

print("Groq response:")
print(response.content)
