"""Tests for Whitl Phase 4 config loading and env overrides."""

from __future__ import annotations

import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from whitl.config import (
    DEFAULT_CONFIG,
    config_path,
    get_config_value,
    load_config,
    parse_config_value,
    save_config,
    set_config_value,
)


class TestConfig(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.home = Path(self.temp_dir.name)

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def test_load_config_uses_defaults_when_missing(self) -> None:
        with mock.patch.dict(os.environ, {}, clear=True):
            config = load_config(self.home)
        self.assertEqual(config["enabled"], DEFAULT_CONFIG["enabled"])

    def test_load_config_merges_file_over_defaults(self) -> None:
        path = config_path(self.home)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text('{"enabled": false}\n', encoding="utf-8")

        with mock.patch.dict(os.environ, {}, clear=True):
            config = load_config(self.home)

        self.assertFalse(config["enabled"])

    def test_env_overrides_take_precedence(self) -> None:
        path = config_path(self.home)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text('{"enabled": false}\n', encoding="utf-8")

        with mock.patch.dict(os.environ, {"WHITL_ENABLED": "true"}, clear=True):
            config = load_config(self.home)

        self.assertTrue(config["enabled"])

    def test_set_and_get_config_value(self) -> None:
        set_config_value("enabled", False, self.home)
        self.assertFalse(get_config_value("enabled", self.home))
        self.assertFalse(json.loads(config_path(self.home).read_text(encoding="utf-8"))["enabled"])

    def test_parse_config_value(self) -> None:
        self.assertTrue(parse_config_value("true"))
        self.assertFalse(parse_config_value("false"))
        self.assertEqual(parse_config_value("42"), 42)
        self.assertEqual(parse_config_value("qwen2.5-coder"), "qwen2.5-coder")

    def test_save_config_writes_json(self) -> None:
        path = save_config(DEFAULT_CONFIG, self.home)
        self.assertTrue(path.exists())
        self.assertEqual(json.loads(path.read_text(encoding="utf-8")), DEFAULT_CONFIG)


if __name__ == "__main__":
    unittest.main()
