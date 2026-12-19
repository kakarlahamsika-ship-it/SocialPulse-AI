
import os
from dotenv import load_dotenv
from groq import Groq

# Load API key
load_dotenv()

api_key = os.getenv("GROQ_API_KEY")

if not api_key:
    raise ValueError("Groq API key missing in .env file")

client = Groq(api_key=api_key)

response = client.chat.completions.create(
    model="openai/gpt-oss-120b",
    messages=[
        {
            "role": "system",
            "content": "You are SocialPulse AI, a helpful social media engagement assistant."
        },
        {
            "role": "user",
            "content": "Suggest three creative Instagram post ideas for a small handmade crafts business."
        }
    ]
)

print("\nSOCIALPULSE AI RESPONSE:\n")
print(response.choices[0].message.content)
