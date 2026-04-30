# Quick Clipboard - Report Structure

This report structure summarizes the full clip/ workspace (clipboard-manager project) and provides
an outline, short section summaries, and a checklist for verification.

## Table of Contents

1. Overview
2. Project Layout
3. Features and UX
4. Architecture and Data Flow
5. Storage and Retention
6. Clipboard Monitoring
7. UI Rendering and Performance
8. CLI and IPC Behavior
9. Installation and Packaging
10. Tests
11. Risks, Gaps, and Future Ideas
12. Verification Checklist

## 1. Overview

- Name: Quick Clipboard
- Purpose: Local clipboard history manager for Linux with tray integration and a compact UI.
- Stack: Python 3.9+, PySide6 (Qt Widgets), JSON + file storage.
- Platforms: Linux (X11 and Wayland).

## 2. Project Layout

- clip/
  - clipboard-manager/
    - README.md: user-facing overview and install/run steps.
    - PROJECT.md: project notes, features, run modes, UX details.
    - INTERNALS.md: internals, stability strategies, and behavior notes.
    - install.sh: distro-aware installer and desktop entry writer.
    - requirements.txt: runtime dependencies (PySide6).
    - setup.py: packaging metadata and console entrypoint.
    - src/clipboard_manager/
      - main.py: entrypoint, IPC server/client, tray wiring.
      - app.py: UI, rendering, and interaction behavior.
      - clipboard_monitor.py: clipboard watcher, dedup, suppression, polling.
      - storage.py: history persistence, pruning, and cleanup.
      - text_utils.py: basic type detection and HTML stripping.
    - tests/
      - test_text_utils.py: unit tests for text utils.

## 3. Features and UX

- Clipboard history for text, URLs, code, and images.
- Search, pinning, and categorized tabs (frequently used, emojis, snippets, clipboard).
- Tray icon with show/hide and background behavior.
- Frameless, rounded window with drop shadow.
- Auto-hide on window deactivation (clipboard-style UX).
- Hotkey-friendly toggle mode.

## 4. Architecture and Data Flow

- Single long-running Qt process with a tray icon and window.
- Single-instance IPC via Unix socket at ~/.clipboard-manager/ipc.sock.
- Clipboard monitor emits text/image updates -> storage adds items -> UI refresh.
- Fast path: hotkey invocations send IPC message without importing Qt.

## 5. Storage and Retention

- Data dir: ~/.clipboard-manager/
- History file: ~/.clipboard-manager/history.json
- Image storage: ~/.clipboard-manager/images/
- Retention rules:
  - 15-day age pruning for unpinned items.
  - Max 200 unpinned items; pinned items always kept.
- Dedup via short content hash; duplicate items bump timestamp.
- Cleanup: removed image files are deleted when no longer referenced.

## 6. Clipboard Monitoring

- Uses QClipboard dataChanged plus a 250ms polling fallback (Wayland reliability).
- Suppression window (~0.35s) prevents self-triggered event loops.
- Text handling prefers mimeData text, falls back to HTML stripping, then to QClipboard.text.
- Image handling:
  - Cheap fingerprint gate before full PNG hashing.
  - Full hash computed only when needed to reduce CPU overhead.

## 7. UI Rendering and Performance

- Deferred refresh on window show to avoid blocking the paint loop.
- Clipboard list builds in batches to prevent UI stalls.
- Image thumbnails scaled with QImageReader and cached in QPixmapCache.
- Rounded UI elements and custom-drawn icons for a cohesive style.

## 8. CLI and IPC Behavior

- CLI options: --show, --toggle, --background.
- IPC actions: SHOW, TOGGLE, BACKGROUND.
- Stale socket cleanup on exit; best-effort unlink on startup.

## 9. Installation and Packaging

- install.sh:
  - Installs system deps by distro, creates venv, installs requirements, editable install.
  - Writes desktop entries for normal and toggle modes.
- setup.py:
  - console_scripts entrypoint: clipboard-manager -> clipboard_manager.main:main.

## 10. Tests

- test_text_utils.py covers HTML tag stripping and basic type detection.

## 11. Risks, Gaps, and Future Ideas

- JSON writes are not atomic (no temp file + rename).
- QPixmapCache size limit not configured.
- Background worker thread for image hashing could reduce UI thread work.
- Max image capture size policy is not enforced.

## 12. Verification Checklist

- [ ] Run app from venv and confirm tray icon appears.
- [ ] Verify hotkey toggle uses IPC (no new process spawn).
- [ ] Copy text, URL, code, and image; confirm correct type labeling.
- [ ] Confirm auto-hide on window deactivation.
- [ ] Test Wayland: ensure polling captures clipboard changes.
- [ ] Validate retention: unpinned items prune after cap and age.
- [ ] Confirm image cleanup removes unused files.
- [ ] Run tests: python -m unittest tests/test_text_utils.py
