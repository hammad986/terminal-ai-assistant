"""
memory.py

Conversation memory management.

Responsibilities:
1. Create chat memory directory
2. Create session file
3. Load conversation
4. Save conversation
5. Add new message
6. Get conversation
7. Get last N messages
8. Clear conversation
"""

import json
import os
from utils import (
    ensure_chat_directory,
    create_session_filename
)


# Ensure chat_memory directory exists from utils.py
ensure_chat_directory()

# Current session filename, timestamped from utils.py
CURRENT_SESSION = create_session_filename()

# Full session path
MEMORY_FILE = os.path.join(
    "chat_memory",
    CURRENT_SESSION
)


def create_memory_file():
    """
    Create an empty JSON conversation file
    if it doesn't already exist.
    """
    if not os.path.exists(MEMORY_FILE):
        with open(
            MEMORY_FILE,
            "w",
            encoding="utf-8"
        ) as file:
            json.dump(
                [],
                file,
                indent=4,
                ensure_ascii=False
            )


def load_memory():
    """
    Safely load conversation memory.

    Returns
    -------
    list
        Conversation list.
    """
    create_memory_file()
    try:
        with open(
            MEMORY_FILE,
            "r",
            encoding="utf-8"
        ) as file:
            data = json.load(file)

            if isinstance(data, list):
                return data

            return []

    except (
        json.JSONDecodeError,
        FileNotFoundError
    ):

        save_memory([])
        return []


def save_memory(conversation):
    """
    Save complete conversation.
    """
    with open(
        MEMORY_FILE,
        "w",
        encoding="utf-8"
    ) as file:
        json.dump(
            conversation,
            file,
            indent=4,
            ensure_ascii=False
        )


def add_message(role, content):
    """
    Append a new message.

    Parameters
    ----------
    role : str

    content : str
    """
    conversation = load_memory()

    conversation.append(
        {
            "role": role,
            "content": content
        }
    )
    save_memory(conversation)


def get_conversation():
    """
    Return complete conversation.
    """
    return load_memory()


def get_last_messages(limit=10):
    """
    Return last N messages.

    Parameters
    ----------
    limit : int
    """
    conversation = load_memory()

    return conversation[-limit:]


def get_total_messages():
    """
    Return total number of messages.
    """
    return len(load_memory())


def delete_last_message():
    """
    Delete last message.
    """
    conversation = load_memory()

    if conversation:
        conversation.pop()

        save_memory(conversation)


def clear_memory():
    """
    Clear current session.
    """
    save_memory([])