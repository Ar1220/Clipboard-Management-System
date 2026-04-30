# Clipboard Manager (Linux) — Project Notes

This document explains the whole project: what it is, how it works, how to install/run it, and common troubleshooting.

---

## What This App Is

Clipboard Manager is a desktop app for Linux that:

- Watches your clipboard in real time (Wayland + X11).
- Saves clipboard history to a local SQLite database.
- Lets you search, browse, preview, and re-copy items.
- Handles text/code/links and images (screenshots copied to clipboard).

The UI is implemented in **PySide6 (Qt6)** with a custom dark theme (QSS).

---

## Main Features

- **Live clipboard capture** via Qt clipboard signals (`QClipboard.dataChanged`).
- **History storage** in SQLite at `~/.config/clipboard_manager/clipboard.db`.
- **Preview pane** with:
  - Text View (syntax highlighting for code)
  - Hex View (for non-image text content)
  - Image View (renders copied images)
  - Web View (optional: depends on Qt WebEngine availability)
- **Context actions** (right-click / 3-dots):
  - Paste to active app
  - Copy to clipboard
  - Edit Content
  - Favorite / Remove favorite
  - Delete
- **Editing support** with a small **Save** button while editing.
- **Pinned items** (appear at the top).
- **Stable ordering**: pinned first, then newest entries, with stable tie-breaking.

---

## How Clipboard Capture Works (Important)

The app uses Qt’s clipboard API (not polling `pyperclip`) so it works reliably on Wayland:

- When the clipboard changes, we read `QMimeData`:
  - `hasImage()` → save as `data:image/png;base64,...`
  - `hasUrls()` → save first URL string
  - `hasText()` → save plain text

This means images are stored as a **data URL** in the database and rendered in **Image View**.

When you copy an image *from the app* back to your system clipboard, the app decodes the base64 and uses:

- `QClipboard.setImage(QImage)` so pasting works as a real image (not base64 text).

To avoid the app re-adding its own clipboard writes as a new history entry, it ignores one clipboard event after it sets clipboard content itself.

---

## Installation / Setup

### Repo-local setup script

From the project folder:

```bash
cd /home/ar/leon/apm21/clipboard_manager
chmod +x setup.sh
./setup.sh
```

If you cannot (or don’t want to) install OS packages (apt/dnf/pacman/zypper), run:

```bash
./setup.sh --skip-system-deps
```

### What `setup.sh` does

- Installs OS dependencies (unless `--skip-system-deps`).
- Creates/updates an app venv at:
  - `~/.local/share/clipboard_manager/venv`
- Installs Python deps into that venv.
- Copies app files into:
  - `~/.local/share/clipboard_manager`
- Creates a launcher script:
  - `~/.local/bin/clipboard-manager`
- Creates a desktop entry:
  - `~/.local/share/applications/clipboard-manager.desktop`

---

## Running the App

### Installed launcher (recommended)

```bash
clipboard-manager
```

If `clipboard-manager` isn’t found:

```bash
~/.local/bin/clipboard-manager
```

### Run from repo (dev mode)

This requires PySide6 installed in the Python environment you’re using:

```bash
cd /home/ar/leon/apm21/clipboard_manager
python3 main.py
```

---

## Project Structure

Top-level files:

- `main.py` — app entry point (Qt app creation, stylesheet)
- `styles.py` — global QSS theme + `COLORS` constants
- `models.py` — `ClipboardEntry` + content type detection + derived fields
- `database.py` — SQLite persistence layer
- `clipboard_listener.py` — clipboard analyzer utilities (clipboard capture is now Qt-based in the main window)
- `setup.sh` — Linux installer (system deps + venv + launcher)

UI package:

- `ui/main_window.py` — main app window (split layout, clipboard capture, actions)
- `ui/sidebar.py` — search + clipboard history list (3-dots button per row)
- `ui/preview_pane.py` — tabbed preview (Text/Hex/Image/Web), Save button while editing
- `ui/metadata_bar.py` — bottom metadata panel
- `ui/context_menu.py` — right-click menus
- `ui/menu_items.py` — custom QWidgetAction menu rows for destructive actions
- `ui/settings_dialog.py` — settings UI + confirmations

---

## Database Notes

Database location:

- `~/.config/clipboard_manager/clipboard.db`

Ordering:

- Pinned first
- Then newest created time
- Tie-breaker by `id DESC` for stable ordering when timestamps match

Images:

- Stored as text `data:image/png;base64,...` (can be large)
- UI avoids showing base64 in the sidebar/title/snippet and renders it in Image View.

---

## Web View (Qt WebEngine)

Web View uses `PySide6.QtWebEngineWidgets` if available.

On some Python versions (notably very new versions like **Python 3.14**), `PySide6-WebEngine` may not have wheels available. In that case:

- The app still works.
- The Web View becomes a fallback label (“Web preview requires PySide6-WebEngine”).

---

## Common Issues & Fixes

### 1) “Clipboard items not showing”

Most common causes:

- App not running, or minimized to tray.
- Clipboard source application provides only non-text mime types.

Current app behavior:

- Captures text, URLs, and images via Qt mime data (Wayland-friendly).

### 2) “Images show as base64 text”

Should not happen for *new entries*:

- Sidebar titles/snippets are normalized for image entries.
- Preview has Image View and hides base64 in Text/Hex view for images.

If you have old DB entries from before the fix:

- They will still exist, but display is normalized on load.

### 3) “Pasting images from app pastes base64”

Fixed by copying images using `QClipboard.setImage(QImage)` instead of `setText()`.

### 4) “List order changes after fast copying (screenshots)”

Fixed by stable ordering in SQL:

- `ORDER BY is_pinned DESC, created_at DESC, id DESC`

### 5) “QAction styling errors / menu weirdness”

Qt doesn’t support `QAction.setStyleSheet()`. Destructive menu rows use a custom widget action instead (`ui/menu_items.py`).

---

## Developer Notes (Quick)

- UI theme is primarily in `styles.py` (QSS). Some components also set local styles; prefer moving styles into QSS if polishing.
- If you change UI files, re-run installer to update the installed copy:

```bash
cd /home/ar/leon/apm21/clipboard_manager
./setup.sh --skip-system-deps
```

---

## Safety / Privacy

- Clipboard history is stored locally on your machine.
- No network calls are required for core functionality.
- Be careful copying sensitive info (passwords, tokens): it can be captured and stored like any other clipboard text.

