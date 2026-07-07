"""Tests for the Whitl CLI JSON contract."""

from __future__ import annotations

import io
import json
import tempfile
import unittest
from contextlib import redirect_stderr
from pathlib import Path
from unittest import mock

from whitl.cli import cmd_process, config_main
from whitl.config import config_path, save_config


class TestCli(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.home = Path(self.temp_dir.name)
        save_config({"enabled": True}, self.home)

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def _stdin(self, payload: dict) -> mock._patch:
        return mock.patch("sys.stdin", io.StringIO(json.dumps(payload)))

    def _stdout(self) -> io.StringIO:
        return io.StringIO()

    @mock.patch("whitl.cli.load_config")
    def test_process_returns_processed_prompt(self, load_config_mock: mock.MagicMock) -> None:
        load_config_mock.return_value = {"enabled": True}
        stdout = self._stdout()
        with self._stdin({"prompt": "Refactor auth."}), redirect_stderr(io.StringIO()), mock.patch(
            "sys.stdout", stdout
        ):
            code = cmd_process()

        self.assertEqual(code, 0)
        result = json.loads(stdout.getvalue())
        self.assertIn("WHITL YAGNI ACTIVE", result["prompt"])
        self.assertIn("Refactor auth.", result["prompt"])
        self.assertFalse(result["redacted"])

    @mock.patch("whitl.cli.load_config")
    def test_process_flags_redacted_secrets(self, load_config_mock: mock.MagicMock) -> None:
        load_config_mock.return_value = {"enabled": True}
        stdout = self._stdout()
        with self._stdin({"prompt": "api_key=sk-live-abc"}), mock.patch("sys.stdout", stdout):
            code = cmd_process()

        self.assertEqual(code, 0)
        result = json.loads(stdout.getvalue())
        self.assertTrue(result["redacted"])
        self.assertNotIn("sk-live-abc", result["prompt"])

    @mock.patch("whitl.cli.load_config")
    def test_process_passthrough_when_disabled(self, load_config_mock: mock.MagicMock) -> None:
        load_config_mock.return_value = {"enabled": False}
        stdout = self._stdout()
        with self._stdin({"prompt": "token=secret"}), mock.patch("sys.stdout", stdout):
            code = cmd_process()

        self.assertEqual(code, 0)
        result = json.loads(stdout.getvalue())
        self.assertEqual(result["prompt"], "token=secret")
        self.assertFalse(result["redacted"])

    def test_config_set_and_get(self) -> None:
        with mock.patch("whitl.config.config_path", return_value=config_path(self.home)):
            with mock.patch("sys.argv", ["whitl", "config", "set", "enabled", "false"]):
                self.assertEqual(config_main(), 0)
            with mock.patch("sys.argv", ["whitl", "config", "get", "enabled"]):
                stdout = io.StringIO()
                with mock.patch("sys.stdout", stdout):
                    self.assertEqual(config_main(), 0)
                self.assertEqual(stdout.getvalue().strip(), "false")


if __name__ == "__main__":
    unittest.main()
