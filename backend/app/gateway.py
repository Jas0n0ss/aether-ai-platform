from typing import Literal

import httpx
from pydantic import BaseModel, Field, ValidationError

from app.routing import ModelAlias, output_reserve


class Message(BaseModel):
    content: str = Field(min_length=1)


class Choice(BaseModel):
    message: Message


class Completion(BaseModel):
    choices: list[Choice] = Field(min_length=1)


GatewayFailureReason = Literal[
    "rate_limit", "timeout", "upstream_unavailable", "authentication", "gateway_error",
]


class GatewayUnavailable(Exception):
    reason: GatewayFailureReason = "gateway_error"


class GatewayRetryable(GatewayUnavailable):
    pass


class GatewayTimeout(GatewayRetryable):
    reason: GatewayFailureReason = "timeout"


class GatewayRateLimited(GatewayRetryable):
    reason: GatewayFailureReason = "rate_limit"


class GatewayUpstreamUnavailable(GatewayRetryable):
    reason: GatewayFailureReason = "upstream_unavailable"


class GatewayAuthenticationFailed(GatewayUnavailable):
    reason: GatewayFailureReason = "authentication"


async def complete_chat(
    client: httpx.AsyncClient, messages: list[dict[str, str]], *, model: ModelAlias = "aether-mock"
) -> str:
    try:
        response = await client.post(
            "/v1/chat/completions",
            json={
                "model": model,
                "messages": messages,
                "max_tokens": output_reserve(model),
                "stream": False,
            },
            timeout=50 if model == "aether-ollama" else client.timeout,
        )
        if response.status_code == 429:
            raise GatewayRateLimited
        if response.status_code == 503:
            raise GatewayUpstreamUnavailable
        if response.status_code in (408, 504):
            raise GatewayTimeout
        if response.status_code in (401, 403):
            raise GatewayAuthenticationFailed
        response.raise_for_status()
        return Completion.model_validate_json(response.content).choices[0].message.content
    except httpx.TimeoutException:
        raise GatewayTimeout from None
    except (httpx.HTTPError, ValidationError):
        raise GatewayUnavailable from None
