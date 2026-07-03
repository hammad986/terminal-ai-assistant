# Crisis-Aware AI Assistant

A terminal-based AI assistant powered by OpenRouter that detects emotional risk levels in user messages and silently logs incidents for follow-up. Built as a small ML internship proof-of-concept.

---

## Description

This project is a conversational AI assistant that goes beyond simple chat. Every user message is analyzed by an LLM-based risk classifier that categorizes input into one of four levels: **SAFE**, **LOW_RISK**, **MEDIUM_RISK**, or **HIGH_RISK**. When a non-safe message is detected, an incident is automatically appended to a JSON log with the user's name (extracted from conversation memory), timestamp, category, confidence, reason, and the original message. The detection happens silently — the user only sees a natural conversation with the assistant.

The project demonstrates practical integration of LLM APIs, prompt engineering for classification, JSON-based memory management, session tracking, file exports, and structured logging.

---

## Features

- **Terminal Chat Interface** — Simple command-line interaction with an AI assistant
- **OpenRouter Integration** — Uses DeepSeek via OpenRouter API
- **LLM-Based Risk Detection** — Classifies messages into SAFE, LOW_RISK, MEDIUM_RISK, or HIGH_RISK
- **Silent Incident Logging** — Non-SAFE messages are logged to `incident_logs/crises_detection.json` without interrupting the chat
- **Name Extraction** — Automatically extracts the user's name from conversation history
- **JSON Conversation Memory** — Session-based persistent memory stored in `chat_memory/`
- **Multi-Format Export** — Export conversations to JSON, TXT, or Markdown
- **Rotating File Logging** — Application logs with automatic rotation
- **Graceful Error Handling** — Safe fallbacks for network errors, JSON corruption, and API failures

---

## Technologies Used

| Technology | Purpose |
|-----------|---------|
| Python 3.10+ | Core language |
| OpenRouter API | LLM provider (DeepSeek model) |
| `requests` | HTTP client for API calls |
| `python-dotenv` | Environment variable management |
| `logging` | Application logging with rotation |
| JSON | Conversation memory and incident storage |

---

## Project Structure

```
.
├── main.py              # Application entry point and chat loop
├── config.py            # API keys, endpoints, model settings
├── llm_client.py        # OpenRouter API client
├── detector.py          # LLM-based risk classifier
├── prompts.py           # System prompts for assistant and detector
├── memory.py            # JSON conversation memory management
├── logger.py            # Logging configuration
├── export.py            # Conversation export (JSON, TXT, MD)
├── utils.py             # Helper utilities (banner, input, session ID)
├── .env                 # Environment variables (not in git)
├── requirements.txt     # Python dependencies
└── README.md            # Project documentation
```

### Runtime Directories (auto-created)

```
chat_memory/           # Session conversation files
exports/               # Exported conversations
logs/                  # Application logs (app.log)
incident_logs/         # Crisis detection incidents
```

---

## Installation Steps

1. **Clone the repository**

```bash
git clone <repository-url>
cd <repository-name>
```

2. **Create a virtual environment**

```bash
python -m venv venv
```

3. **Activate the virtual environment**

- On Windows:
```bash
venv\Scripts\activate
```

- On macOS/Linux:
```bash
source venv/bin/activate
```

4. **Install dependencies**

```bash
pip install -r requirements.txt
```

---

## Environment Variable Setup

Create a `.env` file in the project root:

```env
OPENROUTER_API_KEY=your_openrouter_api_key_here
```

> **Note:** Get your API key from [OpenRouter](https://openrouter.ai/keys). The key is never committed to version control.

---

## How to Run the Project

```bash
python main.py
```

The application will start and display a welcome banner.

---

## Available Terminal Commands

| Command | Description |
|---------|-------------|
| `help` | Show available commands |
| `clear` | Clear the current session memory |
| `list` | List all saved chat sessions |
| `export` | Export conversation to JSON, TXT, and Markdown |
| `exit` | Quit the application |

Any other input is treated as a message to the AI assistant.

---

## Example Usage

```
============================================================
🤖 AI Assistant
Type 'exit' to quit.
============================================================

You : hello
Assistant : Hello! How can I assist you today?

You : my name is Alice
Assistant : Nice to meet you, Alice! How can I help?

You : I feel really overwhelmed and hopeless
Assistant : I'm sorry to hear that. Would you like to talk about what's going on?

You : export

Conversation exported successfully.

You : exit

Goodbye!
```

After the above session, `incident_logs/crises_detection.json` will contain:

```json
[
    {
        "name": "Alice",
        "timestamp": "2025-07-03T14:30:00.000000",
        "category": "MEDIUM_RISK",
        "confidence": 0.85,
        "reason": "User expressed hopelessness and feeling overwhelmed",
        "message": "I feel really overwhelmed and hopeless"
    }
]
```

---

## Example Folder Structure After Running

```
.
├── main.py
├── config.py
├── llm_client.py
├── detector.py
├── prompts.py
├── memory.py
├── logger.py
├── export.py
├── utils.py
├── .env
├── requirements.txt
├── README.md
├── chat_memory/
│   └── session_20250703_143000.json
├── exports/
│   ├── conversation_20250703_143500.json
│   ├── conversation_20250703_143500.txt
│   └── conversation_20250703_143500.md
├── logs/
│   └── app.log
└── incident_logs/
    └── crises_detection.json
```

---

## Future Improvements

- Add support for exporting specific historical sessions
- Implement a simple CLI argument parser for non-interactive mode
- Add unit tests for detector and memory modules
- Support additional LLM providers beyond OpenRouter
- Add a configuration file for customizing prompts and thresholds

---

## Learning Outcomes

- Integrating third-party LLM APIs with proper error handling
- Designing prompt-based classification systems
- Building session-based JSON memory without databases
- Implementing silent background logging that doesn't disrupt UX
- Managing environment variables securely
- Structuring a small but complete Python application

---

## License

This project is licensed under the [MIT License](LICENSE).

---

## Author

Built as an ML internship proof-of-concept to demonstrate practical LLM integration, prompt engineering, and risk detection in conversational AI.
