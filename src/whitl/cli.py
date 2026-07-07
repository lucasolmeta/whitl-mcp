"""Whitl CLI: whitl-process pipeline adapter and whitl config management."""

from __future__ import annotations

import argparse
import json
import sys
from typing import Any

from whitl.config import get_config_value, load_config, parse_config_value, set_config_value
from whitl.pipeline import process_prompt
from whitl.sanitizer import has_secrets


def _read_stdin_json() -> dict[str, Any]:
    if sys.stdin.isatty():
        return {}
    raw = sys.stdin.read()
    if not raw.strip():
        return {}
    return json.loads(raw)


def _emit_json(payload: dict[str, Any]) -> None:
    sys.stdout.write(json.dumps(payload))
    sys.stdout.flush()


def _extract_prompt(payload: dict[str, Any]) -> str:
    prompt = payload.get("prompt")
    if isinstance(prompt, str):
        return prompt
    return ""


def cmd_process() -> int:
    payload = _read_stdin_json()
    prompt = _extract_prompt(payload)
    config = load_config()

    if not config.get("enabled", True):
        _emit_json({"prompt": prompt, "redacted": False})
        return 0

    processed = process_prompt(prompt)
    _emit_json({"prompt": processed, "redacted": has_secrets(prompt)})
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(prog="whitl-process")
    subparsers = parser.add_subparsers(dest="command", required=True)

    process_parser = subparsers.add_parser("process")
    process_parser.set_defaults(func=cmd_process)

    args = parser.parse_args()
    return args.func()


def config_main() -> int:
    parser = argparse.ArgumentParser(prog="whitl")
    subparsers = parser.add_subparsers(dest="command", required=True)

    config_parser = subparsers.add_parser("config")
    config_sub = config_parser.add_subparsers(dest="config_command", required=True)

    get_parser = config_sub.add_parser("get")
    get_parser.add_argument("key", help="Dotted config key, e.g. enabled")
    get_parser.set_defaults(func=_config_get)

    set_parser = config_sub.add_parser("set")
    set_parser.add_argument("key", help="Dotted config key, e.g. enabled")
    set_parser.add_argument("value", help="Value to set (true/false/number/string)")
    set_parser.set_defaults(func=_config_set)

    args = parser.parse_args()
    return args.func(args)


def _config_get(args: argparse.Namespace) -> int:
    try:
        value = get_config_value(args.key)
    except KeyError:
        print(f"Unknown config key: {args.key}", file=sys.stderr)
        return 1
    if isinstance(value, (dict, list)):
        print(json.dumps(value))
    elif isinstance(value, bool):
        print("true" if value else "false")
    else:
        print(value)
    return 0


def _config_set(args: argparse.Namespace) -> int:
    try:
        set_config_value(args.key, parse_config_value(args.value))
    except (ValueError, KeyError) as exc:
        print(f"Failed to set {args.key}: {exc}", file=sys.stderr)
        return 1
    print(f"Set {args.key} = {args.value}")
    return 0
