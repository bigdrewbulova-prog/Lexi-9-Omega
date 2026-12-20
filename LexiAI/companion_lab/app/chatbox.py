"""Browser chat and feedback-driven revision with tab-local conversation history."""
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from app.services.ollama import OllamaError, chat

app = FastAPI(title="Lexi.PHYS Chatbox", docs_url=None, redoc_url=None)
PAGE = Path(__file__).with_name("chatbox.html")


class Prompt(BaseModel):
    prompt: str = Field(min_length=1, max_length=8000)
    revise: bool = False

    def model_prompt(self) -> str:
        if self.revise:
            return "Revise your previous answer using this feedback:\n" + self.prompt
        return self.prompt


class Turn(Prompt):
    reply: str = Field(min_length=1, max_length=24000)


class ChatInput(Prompt):
    history: list[Turn] = Field(default_factory=list, max_length=4)


@app.get("/", include_in_schema=False)
def index():
    return FileResponse(PAGE, media_type="text/html", headers={"Cache-Control": "no-store"})


@app.post("/reply")
def reply(request: ChatInput):
    if not request.prompt.strip():
        raise HTTPException(422, "Enter a message.")
    if request.revise and not request.history:
        raise HTTPException(422, "Send a message before requesting a revision.")

    messages = []
    for turn in request.history:
        messages.extend([
            {"role": "user", "content": turn.model_prompt()},
            {"role": "assistant", "content": turn.reply},
        ])
    messages.append({"role": "user", "content": request.model_prompt()})

    try:
        answer = "".join(chat(messages))
    except OllamaError as exc:
        raise HTTPException(503, str(exc)) from exc
    return {"reply": answer}
