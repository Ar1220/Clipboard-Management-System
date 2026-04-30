# Clipboard Manager (apm21) - Report Structure

## 1. Project Overview
- Purpose: Linux desktop clipboard history manager
- Platform: PySide6 (Qt6) single-process app
- Core value: real-time capture, history, preview, and re-copy

## 2. Key Features
- Clipboard capture via Qt signals
- SQLite persistence
- Search, filter, pin, and favorite
- Preview tabs: Text, Hex (text only), Image, Web (optional)
- Editing with save
- Tray support and paste-to-active
- Auto-cleanup of old entries

## 3. Architecture Summary
- Entry point: `main.py`
- UI orchestration: `ui/main_window.py`
- Data model: `models.py`
- Database layer: `database.py`
- Clipboard analyzer: `clipboard_listener.py`
- Styling: `styles.py`

## 4. Data Flow (Clipboard -> DB -> UI)
1. Qt clipboard change signal fires.
2. Content extracted from QMimeData:
   - Image -> data URL (base64)
   - URL -> string
   - Text -> string
3. De-duplication check in DB.
4. Insert or increment copy count.
5. Sidebar and preview refresh.

## 5. Persistence & Storage
- DB path: ~/.config/clipboard_manager/clipboard.db
- Table: `clipboard_entries`
- Stable ordering: pinned first, then created_at desc, id desc
- Cleanup: deletes old non-pinned entries (default 60 days)

## 6. Content Handling
- Types: text, code, link, note, image
- Images stored as base64 data URLs
- No hex generation for images
- Titles/snippets normalized for images to avoid base64 UI bloat

## 7. UI Components
- Sidebar: search + list with elided text
- Preview pane: tabs + editor + image view
- Metadata bar: timestamps, source app, counts
- Context menus and actions

## 8. Stability & Performance Notes
- Qt clipboard events (Wayland friendly)
- Ignore-next-clipboard-event guard to prevent feedback loops
- Thread-local DB connections
- Background cleanup worker
- Sidebar text eliding for long content

## 9. Dependencies & Setup
- Python packages: PySide6, pyperclip, pygments, pynput
- Setup script: `setup.sh`
- Launcher: ~/.local/bin/clipboard-manager

## 10. Known Limits / Future Enhancements
- Enforce max history
- Store images as files instead of base64
- Virtualized list model for large histories
- Better Wayland support for active-app paste

## 11. References
- User-facing overview: README.md
- Project notes: PROJECT.md
- Internal design notes: INTERNALS.md
