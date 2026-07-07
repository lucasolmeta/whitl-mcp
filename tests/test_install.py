"""Tests for the Whitl installer (config bootstrap, validation, Hammerspoon generation)."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from install import (
    WHITL_CLI_COMMAND,
    WHITL_PROCESS_COMMAND,
    config_path,
    detect_hammerspoon,
    ensure_config,
    ensure_hs_loader,
    hammerspoon_dir,
    validate,
    whitl_hs_dir,
    write_ax_probe,
    write_hammerspoon_init,
)
from whitl.config import DEFAULT_CONFIG


class TestInstall(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.home = Path(self.temp_dir.name)

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def test_ensure_config_creates_defaults(self) -> None:
        path = ensure_config(self.home)
        self.assertTrue(path.exists())
        self.assertEqual(json.loads(path.read_text(encoding="utf-8")), DEFAULT_CONFIG)

    def test_ensure_config_is_idempotent(self) -> None:
        ensure_config(self.home)
        path = config_path(self.home)
        path.write_text('{"enabled": false}\n', encoding="utf-8")
        ensure_config(self.home)
        self.assertEqual(json.loads(path.read_text(encoding="utf-8")), {"enabled": False})

    def test_validate_passes_with_config_and_commands(self) -> None:
        ensure_config(self.home)

        def which_side_effect(command: str) -> str | None:
            if command in {WHITL_PROCESS_COMMAND, WHITL_CLI_COMMAND}:
                return f"/usr/bin/{command}"
            return None

        with mock.patch("install.shutil.which", side_effect=which_side_effect):
            self.assertTrue(validate(self.home))

    def test_validate_fails_without_config(self) -> None:
        def which_side_effect(command: str) -> str | None:
            return f"/usr/bin/{command}"

        with mock.patch("install.shutil.which", side_effect=which_side_effect):
            self.assertFalse(validate(self.home))


class TestDetectHammerspoon(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.home = Path(self.temp_dir.name)

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def test_detect_true_when_hs_config_dir_exists(self) -> None:
        hammerspoon_dir(self.home).mkdir(parents=True)
        self.assertTrue(detect_hammerspoon(self.home))

    def test_detect_false_when_nothing_installed(self) -> None:
        # Neither ~/.hammerspoon nor app bundles exist under temp home
        with mock.patch("install.Path") as mock_path:
            # Let the real Path work for our temp home but make app bundles not exist
            pass
        # Simplest: the temp dir has no .hammerspoon and no app bundles
        self.assertFalse(detect_hammerspoon(self.home))


class TestWriteHammerspoonInit(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.home = Path(self.temp_dir.name)

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def _write(
        self,
        process: str = "/usr/local/bin/whitl-process",
        cli: str = "/usr/local/bin/whitl",
    ) -> Path:
        return write_hammerspoon_init(process, cli, self.home)

    def test_creates_file_at_expected_path(self) -> None:
        path = self._write()
        expected = whitl_hs_dir(self.home) / "init.lua"
        self.assertEqual(path, expected)
        self.assertTrue(path.exists())

    def test_bakes_whitl_process_path(self) -> None:
        path = self._write(process="/usr/local/bin/whitl-process")
        self.assertIn(
            'local WHITL_PROCESS = "/usr/local/bin/whitl-process"',
            path.read_text(encoding="utf-8"),
        )

    def test_bakes_whitl_cli_path(self) -> None:
        path = self._write(cli="/usr/local/bin/whitl")
        self.assertIn(
            'local WHITL_CLI     = "/usr/local/bin/whitl"',
            path.read_text(encoding="utf-8"),
        )

    def test_no_token_placeholders_remain(self) -> None:
        content = self._write().read_text(encoding="utf-8")
        self.assertNotIn("@@WHITL_PROCESS@@", content)
        self.assertNotIn("@@WHITL_CLI@@", content)

    def test_contains_eventtap(self) -> None:
        content = self._write().read_text(encoding="utf-8")
        self.assertIn("hs.eventtap", content)

    def test_contains_webview(self) -> None:
        content = self._write().read_text(encoding="utf-8")
        self.assertIn("hs.webview", content)

    def test_contains_menubar(self) -> None:
        content = self._write().read_text(encoding="utf-8")
        self.assertIn("hs.menubar", content)

    def test_contains_dialog_open_guard(self) -> None:
        content = self._write().read_text(encoding="utf-8")
        self.assertIn("whitlDialogOpen", content)

    def test_contains_submitting_guard(self) -> None:
        content = self._write().read_text(encoding="utf-8")
        self.assertIn("whitlSubmitting", content)

    def test_contains_ax_read_write(self) -> None:
        content = self._write().read_text(encoding="utf-8")
        self.assertIn("AXValue", content)

    def test_contains_clipboard_fallback(self) -> None:
        content = self._write().read_text(encoding="utf-8")
        self.assertIn("pasteboard", content)

    def test_overwrite_on_rerun(self) -> None:
        write_hammerspoon_init("/old/path", "/old/whitl", self.home)
        write_hammerspoon_init("/new/path", "/new/whitl", self.home)
        content = (whitl_hs_dir(self.home) / "init.lua").read_text(encoding="utf-8")
        self.assertIn("/new/path", content)
        self.assertNotIn("/old/path", content)

    def test_creates_parent_directories(self) -> None:
        self._write()
        self.assertTrue(whitl_hs_dir(self.home).is_dir())


class TestWriteAxProbe(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.home = Path(self.temp_dir.name)

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def test_creates_file_at_expected_path(self) -> None:
        path = write_ax_probe(self.home)
        expected = whitl_hs_dir(self.home) / "ax_probe.lua"
        self.assertEqual(path, expected)
        self.assertTrue(path.exists())

    def test_contains_ax_probe_label(self) -> None:
        content = write_ax_probe(self.home).read_text(encoding="utf-8")
        self.assertIn("ax_probe:", content)

    def test_contains_axvalue_check(self) -> None:
        content = write_ax_probe(self.home).read_text(encoding="utf-8")
        self.assertIn("AXValue", content)

    def test_contains_axdomclasslist_check(self) -> None:
        content = write_ax_probe(self.home).read_text(encoding="utf-8")
        self.assertIn("AXDOMClassList", content)

    def test_contains_distinguishable_result(self) -> None:
        content = write_ax_probe(self.home).read_text(encoding="utf-8")
        self.assertIn("distinguishable", content)


class TestEnsureHsLoader(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.home = Path(self.temp_dir.name)

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def test_creates_hs_init_when_absent(self) -> None:
        ensure_hs_loader(self.home)
        hs_init = hammerspoon_dir(self.home) / "init.lua"
        self.assertTrue(hs_init.exists())
        self.assertIn("whitl/init.lua", hs_init.read_text(encoding="utf-8"))

    def test_appends_loader_to_existing_init(self) -> None:
        hs_init = hammerspoon_dir(self.home) / "init.lua"
        hs_init.parent.mkdir(parents=True, exist_ok=True)
        hs_init.write_text("-- existing config\n", encoding="utf-8")
        ensure_hs_loader(self.home)
        content = hs_init.read_text(encoding="utf-8")
        self.assertIn("-- existing config", content)
        self.assertIn("whitl/init.lua", content)

    def test_does_not_duplicate_loader(self) -> None:
        ensure_hs_loader(self.home)
        ensure_hs_loader(self.home)
        content = (hammerspoon_dir(self.home) / "init.lua").read_text(encoding="utf-8")
        self.assertEqual(content.count("whitl/init.lua"), 1)

    def test_idempotent_when_already_present(self) -> None:
        hs_init = hammerspoon_dir(self.home) / "init.lua"
        hs_init.parent.mkdir(parents=True, exist_ok=True)
        hs_init.write_text('dofile(os.getenv("HOME") .. "/.hammerspoon/whitl/init.lua")\n', encoding="utf-8")
        ensure_hs_loader(self.home)
        content = hs_init.read_text(encoding="utf-8")
        self.assertEqual(content.count("whitl/init.lua"), 1)


if __name__ == "__main__":
    unittest.main()
