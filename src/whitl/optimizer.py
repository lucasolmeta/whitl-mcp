"""Prompt compression and YAGNI instruction injection."""

from __future__ import annotations

import re

from whitl.yagni.instructions import build_yagni_context

_SEPARATOR = "\n\n---\n\n"


def compress_prompt(prompt: str) -> str:
    text = re.sub(r"\n{3,}", "\n\n", prompt)
    text = "\n".join(line.rstrip() for line in text.splitlines())
    return text.strip()


def inject_yagni(prompt: str) -> str:
    return f"{build_yagni_context()}{_SEPARATOR}{prompt}"


def optimize_prompt(prompt: str) -> str:
    return inject_yagni(compress_prompt(prompt))
