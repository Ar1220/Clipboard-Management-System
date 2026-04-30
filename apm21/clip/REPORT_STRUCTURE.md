# Clipboard Manager (apm21) - Report Structure

## 1. Executive Summary
- Project name: Clipboard Manager (apm21)
- Purpose: Linux desktop clipboard history manager
- Core value: real-time capture, persistence, preview, and re-copy
- Platform: PySide6 (Qt6) single-process GUI

## 2. Scope and Folder Coverage
- Repository scope: /home/ar/leon/apm21
- Primary app folder: clipboard_manager/
- Subfolders included: clipboard_manager/ui/
- Note: No additional top-level app folders were present in this workspace

## 3. Feature Summary
- Real-time clipboard capture via Qt clipboard signals
- SQLite history storage with stable ordering
- Search, pin, favorite, and delete actions
- Preview tabs: Text, Hex (text only), Image, Web (optional)
- Edit and save clipboard entries
- Tray behavior and paste-to-active
- Automatic cleanup of old entries

## 4. High-Level Architecture
- Entry point and app setup: main.py
- Styling and theme: styles.py
- Data model and content typing: models.py
- Persistence layer: database.py
- Clipboard analysis utilities: clipboard_listener.py
- Main UI orchestration: ui/main_window.py
- UI components: ui/sidebar.py, ui/preview_pane.py, ui/metadata_bar.py
- Menus and actions: ui/context_menu.py, ui/menu_items.py
- Settings dialogs: ui/settings_dialog.py

## 5. Data Flow (Clipboard to UI)
1. Qt clipboard dataChanged signal fires.
2. QMimeData inspected in priority order:
   - Image -> data URL (base64 PNG)
   - URL -> string
   - Text -> string
3. De-duplication by exact content match.
4. Insert new entry or increment copy count.
5. Sidebar list refresh and preview update.

## 6. Data Model and Content Handling
- Content types: text, code, link, note, image
- Derived fields: title, snippet, char_count, hex_data, html_preview
- Image handling:
  - Stored as data URL (base64)
  - Title/snippet normalized for UI
  - Hex view disabled for images

## 7. Persistence Layer
- Database: SQLite
- Default location: ~/.config/clipboard_manager/clipboard.db
- Table: clipboard_entries
- Ordering: pinned first, then created_at desc, id desc
- Cleanup: delete old non-pinned entries (default 60 days)
- Thread-local connection to avoid cross-thread misuse

## 8. UI Structure
- Main window: splitter with sidebar and preview
- Sidebar:
  - Search input
  - Item cards with type icons and metadata
  - Actions menu
  - Text eliding for long strings
- Preview pane:
  - Text view with syntax highlighting
  - Hex view for text
  - Image view with scaling
  - Web view (optional if WebEngine installed)
- Metadata bar:
  - Source app, type, counts, tags, timestamps

## 9. Menus and Actions
- Entry context menu:
  - Paste to active app
  - Copy to clipboard
  - Edit content
  - Favorite toggle
  - Delete
- Actions menu:
  - Delete all
  - Settings
- Custom destructive menu row widget to allow styling

## 10. Settings and Configuration
- Retention days
- Max history size (setting exists; query-level enforcement not implemented)
- Show on startup
- Minimize to tray
- Global hotkey
- Auto-detect code snippets

## 11. Clipboard Capture and Stability
- Event-driven capture via Qt clipboard
- Ignore-next-clipboard-event guard to prevent feedback loops
- Optional X11 helpers for source app detection and paste-to-active
- Wayland supported for capture; some X11 tooling may be limited

## 12. Installation and Runtime
- setup.sh:
  - Installs OS dependencies per distro
  - Creates venv in ~/.local/share/clipboard_manager/venv
  - Installs Python dependencies
  - Copies app files to ~/.local/share/clipboard_manager
  - Creates launcher and desktop entry
- Run options:
  - Installed launcher: clipboard-manager
  - Dev mode: python3 main.py

## 13. Dependencies
- PySide6
- PySide6-WebEngine (optional)
- pyperclip
- pygments
- pynput
- python-xlib (Linux)

## 14. Performance and RAM Notes
- Images stored as base64 data URLs (adds size overhead)
- Sidebar uses eliding to prevent layout bloat
- Preview caches selected image pixmap for smooth resizing
- Cleanup worker limits long-term growth

## 15. Known Limits and Follow-Ups
- Enforce max history at query or insert time
- Store images as files instead of base64 in DB
- Virtualized list model for large histories
- Wayland-friendly alternatives to xdotool features

## 16. Reference Files
- README.md: user-facing overview and setup
- PROJECT.md: project notes and behavior
- INTERNALS.md: internal architecture and stability notes
