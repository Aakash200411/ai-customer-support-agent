
import os

from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI

load_dotenv()

api_key = os.getenv("GOOGLE_API_KEY")
model_name = os.getenv("GEMINI_MODEL", "gemini-3.8-flash")

if not api_key:
    raise ValueError("GOOGLE_API_KEY not found in .env")

llm = ChatGoogleGenerativeAI(
    model=model_name,
    api_key=api_key,
    temperature=0,
)
print("Sending request to Gemini...")
response = llm.invoke(
    "Explain what an AI customer support agent does in 3 sentences."
)

print("\nGemini Response:")
print(response.content[0]["text"])
