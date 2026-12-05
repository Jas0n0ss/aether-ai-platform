from typing import Any, Literal

from fastapi import FastAPI
from pydantic import BaseModel, Field

app = FastAPI(title="Aether deterministic mock upstream")


class MockRequest(BaseModel):
    model: Literal["aether-mock"]
    messages: list[dict[str, Any]] = Field(min_length=1)
    stream: Literal[False] = False


@app.get("/health/live")
async def live() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/v1/chat/completions")
async def complete(body: MockRequest) -> dict[str, Any]:
    return {
        "id": "chatcmpl-aether-mock",
        "object": "chat.completion",
        "created": 0,
        "model": body.model,
        "choices": [
            {
                "index": 0,
                "message": {"role": "assistant", "content": "Aether mock is ready."},
                "finish_reason": "stop",
            }
        ],
        "usage": {"prompt_tokens": 3, "completion_tokens": 6, "total_tokens": 9},
    }
