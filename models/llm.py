from enum import StrEnum


class Roles(StrEnum):
    SYSTEM = "system"
    USER = "user"
    ASSISTANT = "assistant"
    TOOL = "tool"


class MetricNames(StrEnum):
    DURATION_SEC = "duration_sec"
    REQUEST_TOKENS = "request_tokens"
    RESPONSE_TOKENS = "response_tokens"
