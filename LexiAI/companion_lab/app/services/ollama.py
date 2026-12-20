"""Ollama NDJSON transport. Commit text only after a complete valid stream."""
import json
import urllib.error
import urllib.request
from dataclasses import dataclass
from typing import Iterable, Iterator
from app.config import OLLAMA_API_URL, OLLAMA_MODEL

MAX_FRAME_BYTES = 1_048_576
MAX_STREAM_BYTES = 8_388_608
MAX_FRAMES = 8192

class OllamaError(RuntimeError):
    pass

@dataclass(frozen=True)
class ChatResult:
    text: str
    input_tokens: int | None
    output_tokens: int | None
    frames: int
    wire_bytes: int
    done_reason: str | None

def _count(frame, name):
    count = frame.get(name)
    if count is None:
        return None
    if type(count) is not int or count < 0:
        raise OllamaError("Invalid Ollama token count")
    return count

def parse_frames(lines: Iterable[bytes]) -> ChatResult:
    chunks = []
    size = frames = 0
    final = None
    for line in lines:
        size += len(line)
        if len(line) > MAX_FRAME_BYTES or size > MAX_STREAM_BYTES:
            raise OllamaError("Ollama stream exceeds byte limit")
        if not line.strip():
            continue
        frames += 1
        if frames > MAX_FRAMES or final is not None:
            raise OllamaError("Invalid Ollama stream boundaries")
        try:
            frame = json.loads(line.decode("utf-8"))
        except (UnicodeDecodeError, ValueError) as exc:
            raise OllamaError("Malformed Ollama stream frame") from exc
        if not isinstance(frame, dict) or frame.get("error"):
            raise OllamaError("Ollama reported a stream error")
        if type(frame.get("done")) is not bool:
            raise OllamaError("Missing Ollama completion marker")
        message = frame.get("message", {})
        if not isinstance(message, dict) or not isinstance(message.get("content", ""), str):
            raise OllamaError("Invalid Ollama message content")
        chunks.append(message.get("content", ""))
        if frame["done"]:
            final = frame
    if final is None:
        raise OllamaError("Ollama stream ended before completion")
    text = "".join(chunks)
    if not text.strip():
        raise OllamaError("Ollama returned no assistant text")
    reason = final.get("done_reason")
    return ChatResult(text, _count(final, "prompt_eval_count"), _count(final, "eval_count"),
                      frames, size, reason if isinstance(reason, str) else None)

def _payload(messages, model, options=None):
    body = {"model": model, "messages": messages, "stream": True}
    if options is not None:
        body["options"] = options
    return json.dumps(body).encode("utf-8")

def fetch_wire(messages, *, url=None, model=None, options=None) -> list[bytes]:
    req = urllib.request.Request(url or OLLAMA_API_URL,
        data=_payload(messages, model or OLLAMA_MODEL, options),
        headers={"Content-Type": "application/json"}, method="POST")
    lines = []
    size = 0
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            while True:
                line = resp.readline(MAX_FRAME_BYTES + 1)
                if not line:
                    break
                size += len(line)
                if len(line) > MAX_FRAME_BYTES or size > MAX_STREAM_BYTES or len(lines) >= MAX_FRAMES:
                    raise OllamaError("Ollama stream exceeds limits")
                lines.append(line)
    except urllib.error.HTTPError as exc:
        raise OllamaError(f"Ollama HTTP error: {exc.code}") from exc
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        raise OllamaError("Could not read Ollama stream") from exc
    return lines

def chat(messages) -> Iterator[str]:
    # Keep the existing generator contract, but expose no partial/unvalidated text.
    yield parse_frames(fetch_wire(messages)).text

def ping() -> bool:
    req = urllib.request.Request(
        OLLAMA_API_URL,
        data=json.dumps({"model": OLLAMA_MODEL,
            "messages": [{"role": "user", "content": "Reply with: online"}],
            "stream": False}).encode("utf-8"),
        headers={"Content-Type": "application/json"}, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            return resp.status == 200
    except Exception:
        return False
