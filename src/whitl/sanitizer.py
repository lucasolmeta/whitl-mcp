"""PII and credential redaction for developer prompts."""

import re

REDACTED = "[REDACTED]"

ASSIGNMENT_PATTERN = re.compile(
    r"(?i)(api[_-]?key|secret|password|token|credential)\s*[:=]\s*\S+"
)
ENV_PATTERN = re.compile(
    r"(?i)(export\s+)?(api[_-]?key|secret|password|token)\s*=\s*"
    r'["\']?[^\s"\']+["\']?'
)
BEARER_PATTERN = re.compile(r"(?i)bearer\s+[a-z0-9\-._~+/]+=*")
AWS_KEY_PATTERN = re.compile(r"AKIA[0-9A-Z]{16}")

PATTERNS = [
    ASSIGNMENT_PATTERN,
    ENV_PATTERN,
    BEARER_PATTERN,
    AWS_KEY_PATTERN,
]


def sanitize_prompt(prompt: str) -> str:
    result = prompt
    for pattern in PATTERNS:
        result = pattern.sub(REDACTED, result)
    return result


def has_secrets(prompt: str) -> bool:
    return sanitize_prompt(prompt) != prompt
