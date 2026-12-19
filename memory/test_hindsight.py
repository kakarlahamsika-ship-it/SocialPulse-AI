
import os
from dotenv import load_dotenv
from hindsight_client import Hindsight

# Load secret credentials
load_dotenv()

API_KEY = os.getenv("HINDSIGHT_API_KEY")
BASE_URL = os.getenv("HINDSIGHT_BASE_URL")
BANK_ID = os.getenv("HINDSIGHT_BANK_ID")

if not API_KEY:
    raise ValueError("Hindsight API key is missing from .env")

client = Hindsight(
    base_url=BASE_URL,
    api_key=API_KEY
)

try:
    # Save a sample audience insight
    client.retain(
        bank_id=BANK_ID,
        content=(
            "SocialPulse demo audience insight: "
            "The audience prefers short educational posts, "
            "carousel images and friendly captions. "
            "In this sample campaign, carousel posts received "
            "more engagement than plain text posts."
        )
    )

    print("Memory saved successfully!")

    # Retrieve the saved insight
    result = client.recall(
        bank_id=BANK_ID,
        query="What type of social media content does this audience prefer?"
    )

    print("\nRecalled memories:")

    if result.results:
        for memory in result.results:
            print("-", memory.text)
    else:
        print("No memories returned yet. Try again shortly.")

except Exception as error:
    print("Hindsight connection error:", error)

finally:
    client.close()
