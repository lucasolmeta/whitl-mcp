# Whitl YAGNI instruction builder.
#
# Instruction structure adapted from ponytail
# (https://github.com/DietrichGebert/ponytail), MIT License.

from __future__ import annotations

import re
from pathlib import Path

SKILL_PATH = Path(__file__).resolve().parent / "skill.md"


def strip_frontmatter(text: str) -> str:
    return re.sub(r"^---[\s\S]*?---\s*", "", text or "", count=1)


def fallback_instructions() -> str:
    return (
        "WHITL YAGNI ACTIVE\n\n"
        "You are a lazy senior developer. Lazy means efficient, not careless. "
        "The best code is the code never written.\n\n"
        "Before any code, stop at the first rung that holds: YAGNI, stdlib, "
        "native platform, installed dependency, one line, then minimum code. "
        "No unrequested abstractions, avoidable dependencies, boilerplate, or "
        "speculative scaffolding. Deletion over addition. Boring over clever. "
        "Do not simplify away trust-boundary validation, data-loss handling, "
        "security, accessibility, explicitly requested behavior, or one small "
        "runnable check for non-trivial logic."
    )


def build_yagni_context() -> str:
    try:
        body = strip_frontmatter(SKILL_PATH.read_text(encoding="utf-8"))
        return f"WHITL YAGNI ACTIVE\n\n{body}"
    except OSError:
        return fallback_instructions()