#!/usr/bin/env python3
"""Whitl installer: bootstrap config, validate CLIs, and generate the
Hammerspoon keyboard-adapter (Phase 3).

Steps performed by main():
  1. Write ~/.config/whitl/config.json if it does not exist.
  2. Validate config + CLI presence.
  3. Resolve absolute binary paths and generate:
       ~/.hammerspoon/whitl/init.lua   (main Hammerspoon config)
       ~/.hammerspoon/whitl/ax_probe.lua  (AX go/no-go diagnostic)
  4. Ensure ~/.hammerspoon/init.lua loads the Whitl sub-config.
  5. Print the one-time permission steps.
"""

from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

from whitl.config import DEFAULT_CONFIG, config_path, save_config
from whitl.hammerspoon import render_ax_probe_lua, render_init_lua

WHITL_PROCESS_COMMAND = "whitl-process"
WHITL_CLI_COMMAND = "whitl"

# Line appended to ~/.hammerspoon/init.lua to load the Whitl sub-config.
_HS_LOADER_LINE = 'dofile(os.getenv("HOME") .. "/.hammerspoon/whitl/init.lua")\n'
# Marker used to detect whether the loader is already present.
_HS_LOADER_MARKER = "whitl/init.lua"


# ---------------------------------------------------------------------------
# Config bootstrap
# ---------------------------------------------------------------------------


def resolve_command(name: str) -> str:
    return shutil.which(name) or name


def ensure_config(home: Path | None = None) -> Path:
    """Write ~/.config/whitl/config.json on first install."""
    path = config_path(home)
    if path.exists():
        print(f"Config already exists: {path}")
        return path

    path = save_config(DEFAULT_CONFIG, home)
    print(f"Created {path}")
    return path


def validate(home: Path | None = None) -> bool:
    """Verify the config file is present/valid and the CLIs are on PATH."""
    ok = True

    cfg = config_path(home)
    if not cfg.exists():
        print(f"[FAIL] Missing config: {cfg}")
        ok = False
    else:
        try:
            json.loads(cfg.read_text(encoding="utf-8"))
            print(f"[OK] Config: {cfg}")
        except json.JSONDecodeError:
            print(f"[FAIL] Invalid config JSON: {cfg}")
            ok = False

    for command_name in (WHITL_PROCESS_COMMAND, WHITL_CLI_COMMAND):
        if shutil.which(command_name):
            print(f"[OK] {command_name} on PATH: {resolve_command(command_name)}")
        else:
            print(f"[WARN] {command_name} not found on PATH; install with: pip install -e .")
            ok = False

    return ok


# ---------------------------------------------------------------------------
# Hammerspoon helpers
# ---------------------------------------------------------------------------


def hammerspoon_dir(home: Path | None = None) -> Path:
    """Return ~/.hammerspoon (the Hammerspoon config root)."""
    return (home or Path.home()) / ".hammerspoon"


def whitl_hs_dir(home: Path | None = None) -> Path:
    """Return ~/.hammerspoon/whitl (the Whitl sub-config directory)."""
    return hammerspoon_dir(home) / "whitl"


def detect_hammerspoon(home: Path | None = None) -> bool:
    """Return True if Hammerspoon appears to be installed or has been run.

    Checks (in order):
      - ~/.hammerspoon/ directory exists (Hammerspoon has been launched at least once)
      - /Applications/Hammerspoon.app exists
      - ~/Applications/Hammerspoon.app exists
    """
    home = home or Path.home()
    candidates = [
        hammerspoon_dir(home),
        Path("/Applications/Hammerspoon.app"),
        home / "Applications" / "Hammerspoon.app",
    ]
    return any(p.exists() for p in candidates)


def write_hammerspoon_init(
    whitl_process: str,
    whitl_cli: str,
    home: Path | None = None,
) -> Path:
    """Render and write ~/.hammerspoon/whitl/init.lua with baked paths.

    Always overwrites so that re-running install.py picks up path changes.
    Returns the path of the written file.
    """
    dest = whitl_hs_dir(home) / "init.lua"
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(render_init_lua(whitl_process, whitl_cli), encoding="utf-8")
    return dest


def write_ax_probe(home: Path | None = None) -> Path:
    """Write ~/.hammerspoon/whitl/ax_probe.lua (AX go/no-go diagnostic).

    Returns the path of the written file.
    """
    dest = whitl_hs_dir(home) / "ax_probe.lua"
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(render_ax_probe_lua(), encoding="utf-8")
    return dest


def ensure_hs_loader(home: Path | None = None) -> None:
    """Ensure ~/.hammerspoon/init.lua contains a line that loads the Whitl sub-config.

    - If the file does not exist, create it with just the loader line.
    - If it exists but does not yet load Whitl, append the loader line.
    - If it already loads Whitl, do nothing.
    """
    hs_init = hammerspoon_dir(home) / "init.lua"
    hs_init.parent.mkdir(parents=True, exist_ok=True)

    if not hs_init.exists():
        hs_init.write_text(_HS_LOADER_LINE, encoding="utf-8")
        print(f"[OK] Created {hs_init}")
        return

    content = hs_init.read_text(encoding="utf-8")
    if _HS_LOADER_MARKER in content:
        print(f"[OK] {hs_init} already loads Whitl")
        return

    # Append, preserving any existing content
    separator = "" if content.endswith("\n") else "\n"
    hs_init.write_text(content + separator + _HS_LOADER_LINE, encoding="utf-8")
    print(f"[OK] Appended Whitl loader to {hs_init}")


def generate_hammerspoon(home: Path | None = None) -> bool:
    """Resolve binary paths, write init.lua + ax_probe.lua, patch hs init.

    Returns True on success, False if Hammerspoon is not detected.
    """
    if not detect_hammerspoon(home):
        print(
            "\n[SKIP] Hammerspoon not detected.\n"
            "       Install it first:  brew install --cask hammerspoon\n"
            "       Then re-run:       python install.py"
        )
        return False

    whitl_process = resolve_command(WHITL_PROCESS_COMMAND)
    whitl_cli = resolve_command(WHITL_CLI_COMMAND)

    init_path = write_hammerspoon_init(whitl_process, whitl_cli, home)
    print(f"[OK] Wrote {init_path}")
    print(f"     WHITL_PROCESS = {whitl_process}")
    print(f"     WHITL_CLI     = {whitl_cli}")

    probe_path = write_ax_probe(home)
    print(f"[OK] Wrote {probe_path}")

    ensure_hs_loader(home)
    return True


def _print_permission_steps(home: Path | None = None) -> None:
    hs_init = whitl_hs_dir(home) / "init.lua"
    print(
        "\n── Next steps ───────────────────────────────────────────────────────\n"
        "1. Open Hammerspoon and click Reload Config (or restart Hammerspoon).\n"
        "2. Grant Accessibility permission when macOS prompts:\n"
        "   System Settings → Privacy & Security → Accessibility → Hammerspoon ✓\n"
        "3. Grant Input Monitoring permission (required for the Enter eventtap):\n"
        "   System Settings → Privacy & Security → Input Monitoring → Hammerspoon ✓\n"
        "4. Confirm the 🟢 W menu bar item appears.\n"
        "5. Run the AX probe once from the Hammerspoon console to verify Cursor\n"
        f"   chat input is distinguishable:\n"
        f'   dofile(os.getenv("HOME") .. "/.hammerspoon/whitl/ax_probe.lua")\n'
        "────────────────────────────────────────────────────────────────────"
    )


# ---------------------------------------------------------------------------
# main
# ---------------------------------------------------------------------------


def main() -> int:
    if not shutil.which(WHITL_PROCESS_COMMAND):
        print(
            "Warning: whitl-process not on PATH. "
            "Install the package first: pip install -e .",
            file=sys.stderr,
        )

    ensure_config()

    print("\nValidating installation...")
    valid = validate()

    print("\nGenerating Hammerspoon config...")
    hs_ok = generate_hammerspoon()

    if hs_ok:
        _print_permission_steps()

    if valid and hs_ok:
        print("\nWhitl installation complete.")
        return 0

    if not hs_ok:
        # Hammerspoon missing is a soft failure; config + CLI are what matter
        if valid:
            print("\nWhitl Phase 1/2 installation complete (Phase 3 pending Hammerspoon).")
            return 0

    print("\nInstallation finished with issues.", file=sys.stderr)
    return 1


if __name__ == "__main__":
    sys.exit(main())
