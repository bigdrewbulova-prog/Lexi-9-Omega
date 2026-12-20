# LEXI.PHYS Companion Lab V1

A modular local-first AI companion laboratory built around the existing Ollama `lexi` model.

## Installation

1. Create and activate a Python virtual environment:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

2. Install dependencies:

```bash
pip install -r requirements.txt
```

3. Copy `.env.example` to `.env` and update as needed:

```bash
cp .env.example .env
```

## Launch

Start the server:

```bash
uvicorn app.main:app --host 127.0.0.1 --port 8765 --reload
```

## Endpoints

- `GET /health`
- `POST /chat`
- `POST /memory`
- `GET /memory/search`
- `GET /system/status`
- `POST /labs`
- `GET /labs`
- `GET /labs/{experiment_id}`

## Notes

- Uses Ollama at `http://127.0.0.1:11434/api/chat`
- Uses SQLite for persistence
- Designed to preserve `/health` and `/chat` compatibility with the Android companion client

## Browser chat and reply revision

With Companion Lab running, open <http://127.0.0.1:8765/chatbox/>.
Send a message, choose **Improve last reply**, and describe the correction.
The original and revised answers stay visible. Later messages carry up to four
recent exchanges (up to 8,000 characters per prompt and 24,000 per answer).
Feedback applies within the current tab. Reload or choose **New chat** to clear it.
The chatbox uses the existing Ollama adapter and does not write to the memory database.

To launch just the chatbox from this directory with Python 3.10+ and local Ollama:

```bash
python3 -m venv .venv-chatbox
.venv-chatbox/bin/python -m pip install 'fastapi>=0.111,<1' 'pydantic>=2,<3' 'uvicorn>=0.24,<1' 'python-dotenv>=1,<2'
OLLAMA_MODEL=lexi .venv-chatbox/bin/python -m uvicorn app.chatbox:app --host 127.0.0.1 --port 8765
```

Open <http://127.0.0.1:8765/> for the standalone launch. Set
`OLLAMA_MODEL` to the installed model tag you want to use.
