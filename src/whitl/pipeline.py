"""Core prompt processing pipeline (sanitize → compress → YAGNI inject)."""

from __future__ import annotations

from whitl.optimizer import optimize_prompt
from whitl.sanitizer import sanitize_prompt


def process_prompt(prompt: str) -> str:
    sanitized = sanitize_prompt(prompt)
    return optimize_prompt(sanitized)