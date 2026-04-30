# Quick Clipboard — Project Notes

A dark-themed clipboard history manager built with **PySide6 / Qt Widgets**. It runs in the background via a **system tray icon** and shows a compact “Emoji and more” style UI for quick clipboard recall, snippets, and emoji picking.

## Features

- Clipboard history for text, URLs, code blocks, and images
- Search clipboard history
- Pin / unpin items
- “Frequently used” page (emojis + snippets + recent)
- System tray integration (click to open)
- Frameless rounded window with drop shadow
- Window can be **dragged from the header** and **resized from edges/corners**
- Auto-hide when the window loses focus (Windows clipboard-like)
- Single-instance behavior for hotkeys (no “many windows” / RAM growth)
- Hotkey-friendly **toggle** mode (`--toggle`) and background mode (`--background`)

## Tech Stack

- Python `>= 3.9`
- `PySide6` (Qt6 Widgets)
- Local JSON + image file storage (no server)

## Repository Layout

- `src/clipboard_manager/`
  - `main.py` — app entrypoint + tray wiring
  - `app.py` — UI (window, tabs, cards, styling) misunderstood 
  - `clipboard_monitor.py` — clipboard watcher + setters
  - `storage.py` — persistence + history/snippets/emoji lists
- `install.sh` — installer (creates venv, installs deps, creates desktop entry)
- `requirements.txt` — Python dependencies (currently only `PySide6`)
- `ClipboardManager.desktop` — sample desktop entry (template)
- `clipboard-manager-toggle.desktop` — desktop entry for Super+V toggle

## Install (recommended)

```bash
cd "clip/clipboard-manager"
./install.sh
```

What `install.sh` does:

1. Installs system deps for your distro (Qt platform libs, etc.)
2. Creates `.venv/` if missing
3. Installs Python deps
4. Installs this project into the venv with `pip install -e .`
5. Writes `~/.local/share/applications/clipboard-manager.desktop`
6. Writes `~/.local/share/applications/clipboard-manager-toggle.desktop`

## Run

### From the virtualenv

```bash
cd "clip/clipboard-manager"
source .venv/bin/activate
clipboard-manager
```

### Recommended background + Super+V toggle

Run once (autostart-style):

```bash
clipboard-manager --background
```

Then set your keyboard shortcut (Super+V) to:

```bash
gtk-launch clipboard-manager-toggle
```

### GNOME Super+V (no spinner)

On some GNOME/Ubuntu versions, running a command directly from a custom keyboard
shortcut shows a “busy” cursor. Work around this by launching via a `.desktop`
entry with `StartupNotify=false`:

1. Run `./install.sh` (it installs `clipboard-manager-toggle.desktop`)
2. In GNOME keyboard shortcuts, set **Command** to `gtk-launch clipboard-manager-toggle`

### Without installing the package (dev shortcut)

```bash
cd "clip/clipboard-manager"
source .venv/bin/activate
PYTHONPATH=src python3 -m clipboard_manager.main
```

## UI Overview

The window contains:

- **Title bar**: “Emoji and more” + close button  
  - Drag from here to move the window.
- **Tabs**:
  - Frequently used
  - Emojis
  - Snippets
  - Clipboard
- **Clipboard tab**:
  - Search bar
  - Scrollable list of clipboard items (cards)

### Drag & Resize Behavior

- Dragging: implemented using Qt’s system move when available (`startSystemMove()`), with a fallback to manual move.
- Resizing: implemented using Qt’s system resize (`startSystemResize()`), activated from edges/corners.

### Auto-hide Behavior

- When the window loses focus (you click another app), it hides automatically.
- When you press Super+V again (toggle), it shows again near the cursor.

## Data Storage

Data is stored locally under the user home directory:

- `~/.clipboard-manager/history.json` — metadata for clipboard history
- `~/.clipboard-manager/images/` — saved images captured from the clipboard

Pinned items are kept; unpinned history is capped (see `storage.py`).

## Development Notes

- Code uses a `src/` layout; running `python -m clipboard_manager.main` from the repo root requires either:
  - installing the package (`pip install -e .`), or
  - setting `PYTHONPATH=src`
- If you change UI code in `src/clipboard_manager/`, reinstall is not required when using editable install (`pip install -e .`). Just restart the app.

## Troubleshooting

- **No tray icon**: some minimal WMs/panels don’t support trays; run from terminal and it will still work.
- **Wayland clipboard quirks**: some compositors limit clipboard signals while apps are unfocused; the app uses `dataChanged` plus a polling fallback.
- **Emojis look like boxes**: install a color emoji font (e.g. Noto Color Emoji).

## CLI Options

- `clipboard-manager --show` — show window near cursor (default)
- `clipboard-manager --toggle` — toggle show/hide (best for hotkeys)
- `clipboard-manager --background` — run in tray without showing the window

## Quick Commands

- Reinstall project into venv:
  - `source .venv/bin/activate && pip install -e .`
- Run:
  - `source .venv/bin/activate && clipboard-manager`
