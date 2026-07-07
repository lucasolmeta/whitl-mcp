"""Whitl configuration: ~/.config/whitl/config.json with env overrides."""

from __future__ import annotations

import json
import os
from copy import deepcopy
from pathlib import Path
from typing import Any

DEFAULT_CONFIG: dict[str, Any] = {
    "enabled": True,
}

_ENV_BOOL_MAP: dict[str, str] = {
    "WHITL_ENABLED": "enabled",
}


def config_path(home: Path | None = None) -> Path:
    return (home or Path.home()) / ".config" / "whitl" / "config.json"


def _parse_bool(value: str) -> bool:
    return value.strip().lower() in {"1", "true", "yes", "on"}


def _set_nested(config: dict[str, Any], dotted_key: str, value: Any) -> None:
    parts = dotted_key.split(".")
    node = config
    for part in parts[:-1]:
        child = node.setdefault(part, {})
        if not isinstance(child, dict):
            raise ValueError(f"Cannot set {dotted_key}: {part} is not an object")
        node = child
    node[parts[-1]] = value


def _get_nested(config: dict[str, Any], dotted_key: str) -> Any:
    node: Any = config
    for part in dotted_key.split("."):
        if not isinstance(node, dict) or part not in node:
            raise KeyError(dotted_key)
        node = node[part]
    return node


def _deep_merge(base: dict[str, Any], override: dict[str, Any]) -> dict[str, Any]:
    merged = deepcopy(base)
    for key, value in override.items():
        if key in merged and isinstance(merged[key], dict) and isinstance(value, dict):
            merged[key] = _deep_merge(merged[key], value)
        else:
            merged[key] = value
    return merged


def _apply_env_overrides(config: dict[str, Any]) -> dict[str, Any]:
    result = deepcopy(config)
    for env_var, key in _ENV_BOOL_MAP.items():
        if env_var in os.environ:
            _set_nested(result, key, _parse_bool(os.environ[env_var]))
    return result


def load_config(home: Path | None = None) -> dict[str, Any]:
    """Load config.json, merge with defaults, then apply WHITL_* env overrides."""
    path = config_path(home)
    file_config: dict[str, Any] = {}
    if path.exists():
        file_config = json.loads(path.read_text(encoding="utf-8"))
    merged = _deep_merge(DEFAULT_CONFIG, file_config)
    return _apply_env_overrides(merged)


def save_config(config: dict[str, Any], home: Path | None = None) -> Path:
    path = config_path(home)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(config, indent=2) + "\n", encoding="utf-8")
    return path


def get_config_value(key: str, home: Path | None = None) -> Any:
    return _get_nested(load_config(home), key)


def set_config_value(key: str, value: Any, home: Path | None = None) -> Path:
    path = config_path(home)
    file_config: dict[str, Any] = {}
    if path.exists():
        file_config = json.loads(path.read_text(encoding="utf-8"))
    _set_nested(file_config, key, value)
    return save_config(file_config, home)


def parse_config_value(raw: str) -> Any:
    lowered = raw.lower()
    if lowered in {"true", "false"}:
        return lowered == "true"
    if raw.isdigit():
        return int(raw)
    return raw
