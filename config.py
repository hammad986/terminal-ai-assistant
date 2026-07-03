# Importing necessary libraries
import os
from dotenv import load_dotenv

# loading environment variables from .env file
load_dotenv()

# OpenRouter API Key
API_KEY = os.getenv("OPENROUTER_API_KEY")

if not API_KEY:
    raise ValueError(
        "OPENROUTER_API_KEY not found. Please check your .env file."
    )

# OpenRouter Endpoint
BASE_URL = "https://openrouter.ai/api/v1/chat/completions"

# Default Model
MODEL_NAME = "deepseek/deepseek-chat-v3-0324"

# HTTP Headers
HEADERS = {
    "Authorization": f"Bearer {API_KEY}",
    "Content-Type": "application/json",
    "HTTP-Referer": "http://localhost",
    "X-Title": "AI Text Classification Project"
}

# API Settings
TEMPERATURE = 0.2
MAX_TOKENS = 1000
REQUEST_TIMEOUT = 30

# print("Configuration loaded successfully.")
# print(f"Using model: {MODEL_NAME}")
# print(f"API Key: {API_KEY}")