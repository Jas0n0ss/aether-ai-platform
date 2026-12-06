import asyncio
import os
from typing import Any, Literal

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

app = FastAPI(title="Aether deterministic mock upstream")


class MockRequest(BaseModel):
    model: Literal["aether-mock", "aether-mock-backup"]
    messages: list[dict[str, Any]] = Field(min_length=1)
    stream: Literal[False] = False


@app.get("/health/live")
async def live() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/v1/chat/completions")
async def complete(body: MockRequest) -> dict[str, Any]:
    first = body.messages[0]
    content = first.get("content")
    marker = content.split("\n", 1)[0] if isinstance(content, str) else ""
    if body.model == "aether-mock" and first.get("role") == "system" and marker == "aether:reviewer:1":
        fault = os.getenv("AETHER_MOCK_REVIEW_FAILURE", "")
        if not fault and os.getenv("AETHER_MOCK_REVIEW_RATE_LIMIT") == "1":
            fault = "429"
        if fault == "timeout":
            await asyncio.sleep(8)
        elif fault in ("429", "503", "401"):
            raise HTTPException(int(fault), "Simulated reviewer failure")
    replies = {
        "aether:planner:1": "Mock plan: outline the requested work.",
        "aether:executor:1": "Mock execution: produce the planned result.",
        "aether:reviewer:1": "Mock review: verify the result against the task.",
    }
    reply = replies.get(marker, "Aether mock is ready.") if first.get("role") == "system" else (
        "Aether mock is ready."
    )
    return {
        "id": "chatcmpl-aether-mock",
        "object": "chat.completion",
        "created": 0,
        "model": body.model,
        "choices": [
            {
                "index": 0,
                "message": {"role": "assistant", "content": reply},
                "finish_reason": "stop",
            }
        ],
        "usage": {"prompt_tokens": 3, "completion_tokens": 6, "total_tokens": 9},
    }
