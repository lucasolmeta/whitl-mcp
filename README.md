# Whitl

Whitl is a local-first developer tool that shaves down and sanitizes your AI prompts
before they leave your machine. Named after the process of shaving away extraneous
material, Whitl rewrites a prompt end-to-end — stripping secrets and trimming bloat, then
prepending a YAGNI ruleset — while the text is still local in your IDE's chat input.

The core is a small Python pipeline exposed through a CLI. The always-on delivery
mechanism (Phase 3) is a macOS keyboard-layer hook built on
[Hammerspoon](https://www.hammerspoon.org/) that intercepts the prompt on Enter, runs it
through the pipeline, and shows an approval step before submitting.

## Why the keyboard layer

Cursor's built-in chat with subscription models can't be transparently rewritten at the
network layer, and Cursor hooks can't mutate prompt text. The only place Whitl can rewrite
a prompt end-to-end — including redacting secrets before they leave the machine — is the
keyboard layer, while the prompt is still local text in the chat input.

## Core capabilities

- **PII / secret sanitization** — regex-based redaction of keys, tokens, passwords, and
  credentials (`sanitizer.py`).
- **Token optimization** — whitespace/boilerplate compression plus a prepended YAGNI
  ruleset to encourage tight, minimal code generation (`optimizer.py`, `yagni/`).
- **One pipeline, one entry point** — `process_prompt()` (`pipeline.py`) is the single
  processing function, exposed via the `whitl-process` CLI.
- **One config file** — everything reads `~/.config/whitl/config.json` (`{ "enabled": true }`),
  overridable with `WHITL_ENABLED`.

## Architecture

```
Keyboard Adapter (Phase 3)   Hammerspoon Enter-hook → whitl-process → approval → submit
        │ calls
Core Engine (Phase 2)        pipeline.process_prompt() → sanitize → compress → YAGNI
        │ reads
Configuration                ~/.config/whitl/config.json → { enabled }
```

## Install

### Step 1 — Install the Python package

```bash
pip install -e .        # installs whitl-process + whitl CLIs
```

### Step 2 — Install Hammerspoon (macOS)

```bash
brew install --cask hammerspoon
# or download from https://www.hammerspoon.org/
```

### Step 3 — Run the installer

```bash
python install.py
```

This does:

1. Creates `~/.config/whitl/config.json` (first run only).
2. Validates `whitl-process` and `whitl` are on PATH.
3. Resolves absolute binary paths and writes:
   - `~/.hammerspoon/whitl/init.lua` — the full Hammerspoon keyboard adapter.
   - `~/.hammerspoon/whitl/ax_probe.lua` — AX go/no-go diagnostic.
4. Patches `~/.hammerspoon/init.lua` to load the Whitl sub-config.

> Re-run `python install.py` any time you reinstall the Python package or the binary
> location changes — it refreshes the baked paths.

### Step 4 — Grant macOS permissions

1. Open Hammerspoon and click **Reload Config** (or restart it).
2. **System Settings → Privacy & Security → Accessibility** → enable **Hammerspoon**.
3. **System Settings → Privacy & Security → Input Monitoring** → enable **Hammerspoon**
   (required for the Enter eventtap to observe key events system-wide).
4. Reload config again after granting permissions.
5. Confirm the **🟢 W** menu bar icon appears.

### Step 5 — AX probe (go/no-go check)

Cursor is an Electron app; the chat input's Accessibility role may vary across versions.
Before relying on the hook, verify it works:

1. Click into the Cursor chat input and type a few characters.
2. In the Hammerspoon console (menu bar icon → **Open Console**), run:

```lua
dofile(os.getenv("HOME") .. "/.hammerspoon/whitl/ax_probe.lua")
```

3. Read the output. You should see either:
   - `ax_probe: RESULT → chat input IS distinguishable ✓` — the hook will work.
   - `ax_probe: RESULT → chat input NOT distinguishable` — see the fallback notes in
     `notes.md §'Scoping plain Enter'`.

## Usage

### Always-on keyboard hook

After setup, just type a prompt in Cursor's chat input and press **Enter**. Whitl
intercepts the keystroke, runs the pipeline, and shows an approval dialog:

```
┌─────────────────────────────────────────────┐
│  Whitl — review before send                  │
├─────────────────────────────────────────────┤
│  (scrollable processed prompt text)          │
├─────────────────────────────────────────────┤
│   [Cancel]    [Edit]    [Send ✓]             │
└─────────────────────────────────────────────┘
```

- **Send ✓** — write processed text back and submit to Cursor.
- **Edit** — write processed text back into the chat input without submitting.
- **Cancel** — close the dialog; your original text is untouched.

### Key scheme

| Key | Behaviour |
|-----|-----------|
| `Enter` | Whitl pipeline (chat input focused, Whitl enabled) |
| `Shift+Enter` | Newline in the prompt — passes through untouched |
| `Cmd+Enter` | Raw bypass — submits the prompt as-is, skipping Whitl entirely |
| `Enter` elsewhere | Normal — editor, terminal, dialogs are unaffected |

### Toggle Whitl on/off

**Menu bar** (instant, no terminal required):

Click the **🟢 W** / **⚪️ W** icon in the menu bar → choose **Enabled** or **Disabled**.

**Terminal**:

```bash
whitl config set enabled false   # disable
whitl config set enabled true    # re-enable
whitl config get enabled         # check current state
```

All three surfaces (menu bar, terminal, Hammerspoon toggle) read and write the same
`~/.config/whitl/config.json` file and are always in sync.

When Whitl is disabled, plain `Enter` submits the prompt unchanged (no approval dialog,
no pipeline). `Cmd+Enter` always bypasses regardless of the enabled state.

### CLI (direct use)

`whitl-process` reads a JSON prompt on stdin and writes JSON to stdout:

```bash
echo '{"prompt": "token=secret\n\nRefactor auth."}' | whitl-process process
# {"prompt": "...YAGNI ruleset...\n\n---\n\n[REDACTED]\n\nRefactor auth.", "redacted": true}
```

## Limitations

- **macOS only** for v1 (an AutoHotkey adapter for Windows is possible later).
- **~100–300 ms latency** per submit (read → process → webview render).
- Depends on Cursor's chat input being AX-distinguishable and `AXValue`-readable (verify
  with `ax_probe.lua`; clipboard fallback activates automatically when AX read fails).
- The approval dialog and `whitlDialogOpen` guard compensate for scoping or timing edge
  cases — if the processed text looks wrong, click **Cancel** and the original is safe.

## Status

- **Phase 1 — Packaging, CLI, config:** done
- **Phase 2 — Processing engine (sanitizer + optimizer):** done
- **Phase 3 — Keyboard interception (Hammerspoon):** done

See `notes.md` for the full implementation blueprint.
