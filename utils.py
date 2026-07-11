from datetime import datetime
import uuid
import os


CHAT_MEMORY_DIR = "chat_memory"

def create_session_filename():
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    return f"session_{timestamp}.json"


def ensure_chat_directory():
    if not os.path.exists(CHAT_MEMORY_DIR):
        os.makedirs(CHAT_MEMORY_DIR)
        

# It generates a unique session ID using UUID and returns the first 12 characters of the hex representation.
def generate_session_id():
    return uuid.uuid4().hex[:12]

# It prints a simple banner in the console.
def print_banner():
    print("=" * 60)
    print("🤖 AI Assistant")
    print("Type 'exit' to quit.")
    print("=" * 60)


def get_user_input():
    while True:
        message = input("\nYou : ").strip()

        if message:
            return message

        print("Please enter a valid message.")
