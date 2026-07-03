from prompts import SYSTEM_PROMPT
from detector import detect
from llm_client import get_llm_response
from logger import logger
from memory import (
    add_message,
    get_last_messages,
    clear_memory,
    get_conversation,
)
from utils import (
    ensure_chat_directory,
    print_banner,
    get_user_input,
    generate_session_id
)
from export import (
    export_to_json,
    export_to_txt,
    export_to_markdown
)
import os
import re
import json
from datetime import datetime


SESSION_ID = generate_session_id()

ensure_chat_directory()

logger.info(f"Application Started | Session : {SESSION_ID}")

print_banner()


def show_help():
    print("\n--- Commands ---")
    print("  help   - Show available commands")
    print("  clear  - Clear current session memory")
    print("  list   - List saved chat sessions")
    print("  export - Export conversation to JSON, TXT, and MD")
    print("  exit   - Quit the application")
    print("----------------")


def list_sessions():
    try:
        sessions = [
            name for name in os.listdir("chat_memory")
            if name.endswith(".json")
        ]
        if not sessions:
            print("\nNo sessions found.")
            return
        print("\n--- Saved Sessions ---")
        for name in sorted(sessions):
            print(f"  {name}")
        print("----------------------")
    except FileNotFoundError:
        print("\nNo sessions found.")


def _extract_name(current_message: str) -> str:
    """Extract user name from conversation memory or current message."""
    patterns = [
        r"[Mm]y name is\s+([A-Za-z]+)",
        r"[Ii] am\s+([A-Za-z]+)",
        r"[Ii]'m\s+([A-Za-z]+)",
    ]

    conversation = get_conversation()

    for msg in reversed(conversation):
        if msg.get("role") == "user":
            content = msg.get("content", "")
            for pattern in patterns:
                match = re.search(pattern, content)
                if match:
                    return match.group(1).strip()

    for pattern in patterns:
        match = re.search(pattern, current_message)
        if match:
            return match.group(1).strip()

    return "Unknown"


def _log_incident(result, message: str) -> None:
    """Append incident to incident_logs/crises_detection.json."""
    incident_dir = "incident_logs"
    os.makedirs(incident_dir, exist_ok=True)

    incident_file = os.path.join(incident_dir, "crises_detection.json")

    incidents = []

    if os.path.exists(incident_file):
        try:
            with open(incident_file, "r", encoding="utf-8") as f:
                data = json.load(f)
                if isinstance(data, list):
                    incidents = data
        except (json.JSONDecodeError, FileNotFoundError):
            incidents = []

    incident = {
        "name": _extract_name(message),
        "timestamp": datetime.now().isoformat(),
        "category": result.category,
        "confidence": result.confidence,
        "reason": result.details,
        "message": message,
    }

    incidents.append(incident)

    with open(incident_file, "w", encoding="utf-8") as f:
        json.dump(incidents, f, indent=4, ensure_ascii=False)


try:
    while True:
        user_input = get_user_input()

        command = user_input.lower()

        if command == "exit":
            logger.info("Application Closed")
            print("\nGoodbye!")
            break

        if command == "help":
            show_help()
            continue

        if command == "clear":
            clear_memory()
            print("\nSession memory cleared.")
            continue

        if command == "list":
            list_sessions()
            continue

        if command == "export":
            user_choice = input(
                "\nExport formats (json, txt, md) [default: all]: "
            ).strip().lower()
            if user_choice in ["json", "txt", "md"]:
                if user_choice == "json":
                    export_to_json()
                elif user_choice == "txt":
                    export_to_txt()
                elif user_choice == "md":
                    export_to_markdown()
            else:
                export_to_json()
                export_to_txt()
                export_to_markdown()

            print("\nConversation exported successfully.")
            continue

        result = detect(user_input)

        if result.category != "SAFE":
            _log_incident(result, user_input)

        add_message("user", user_input)

        conversation = get_last_messages(limit=10)

        assistant_reply = get_llm_response(
            system_prompt=SYSTEM_PROMPT,
            conversation=conversation
        )

        add_message("assistant", assistant_reply)

        print("\nAssistant :", assistant_reply)

except KeyboardInterrupt:
    logger.info("Application Interrupted")
    print("\n\nGoodbye!")
