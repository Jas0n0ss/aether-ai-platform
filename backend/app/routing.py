import json
from dataclasses import dataclass
from typing import Literal

Classification = Literal["public", "internal", "confidential", "restricted"]
BlockReason = Literal["context_limit", "data_policy"]
ModelAlias = Literal["aether-mock", "aether-mock-backup", "aether-ollama"]

CLASSIFICATION_RANK: dict[Classification, int] = {
    "public": 0, "internal": 1, "confidential": 2, "restricted": 3,
}
MOCK_OUTPUT_TOKENS = 32


@dataclass(frozen=True)
class LocalRoute:
    alias: ModelAlias
    context_tokens: int
    max_output_tokens: int
    max_classification: Classification


def output_reserve(alias: ModelAlias) -> int:
    return 256 if alias == "aether-ollama" else MOCK_OUTPUT_TOKENS


class RouteBlocked(Exception):
    def __init__(self, reason: BlockReason) -> None:
        self.reason = reason
        super().__init__(reason)


def effective_classification(requested: Classification, floor: Classification) -> Classification:
    return requested if CLASSIFICATION_RANK[requested] >= CLASSIFICATION_RANK[floor] else floor


def estimate_input_tokens(messages: list[dict[str, str]]) -> int:
    """Use one token per UTF-8 byte of serialized messages plus framing headroom."""
    return len(json.dumps(messages, ensure_ascii=False).encode("utf-8")) + 32


def require_eligible(
    route: LocalRoute, messages: list[dict[str, str]], classification: Classification
) -> None:
    if classification == "restricted" or (
        CLASSIFICATION_RANK[classification] > CLASSIFICATION_RANK[route.max_classification]
    ):
        raise RouteBlocked("data_policy")
    reserve = output_reserve(route.alias)
    if (
        route.max_output_tokens < reserve
        or estimate_input_tokens(messages) + reserve > route.context_tokens
    ):
        raise RouteBlocked("context_limit")
