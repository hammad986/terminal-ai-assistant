"""
llm_client.py

OpenRouter API Client
"""

import requests
from logger import logger
from config import (
    BASE_URL,
    HEADERS,
    MODEL_NAME,
    TEMPERATURE,
    MAX_TOKENS,
    REQUEST_TIMEOUT
)

def call_llm(messages):
    """
    Send a raw message list to the LLM and return the assistant's text.

    Parameters
    ----------
    messages : list[dict]
        OpenAI-compatible message list.

    Returns
    -------
    str
        Assistant reply or error message.
    """
    payload = {
        "model": MODEL_NAME,
        "messages": messages,
        "temperature": TEMPERATURE,
        "max_tokens": MAX_TOKENS
    }

    try:
        response = requests.post(
            BASE_URL,
            headers=HEADERS,
            json=payload,
            timeout=REQUEST_TIMEOUT
        )

        response.raise_for_status()

        result = response.json()

        assistant_reply = (
            result["choices"][0]["message"]["content"]
        )

        return assistant_reply.strip()

    except requests.exceptions.Timeout:
        logger.exception("Request Timeout")
        return "Error: Request timed out."

    except requests.exceptions.HTTPError as error:
        logger.exception("HTTP Error")
        return f"HTTP Error : {error}"

    except requests.exceptions.RequestException as error:
        logger.exception("Network Error")
        return f"Network Error : {error}"

    except KeyError:
        logger.exception("Unexpected API Response")
        return "Error: Unexpected response format."

    except Exception as error:
        logger.exception("Unexpected Error")
        return f"Unexpected Error : {error}"

def get_llm_response(system_prompt, conversation):
    """
    Build messages from system prompt + conversation history,
    then call the LLM.

    Parameters
    ----------
    system_prompt : str
    conversation : list[dict]

    Returns
    -------
    str
        Assistant reply or error message.
    """

    messages = [
        {
            "role": "system",
            "content": system_prompt
        }
    ]

    messages.extend(conversation)

    return call_llm(messages)
