# Clipboard Manager (apm21) — Internal Architecture & Stability Notes

This document is a *technical, internal* companion to `clipboard_manager/PROJECT.md`. It explains how the app works end‑to‑end inside the `apm21/clipboard_manager` project, what has already been implemented for stability, and where RAM usage comes from (especially for images).

If you’re new to the codebase, start with `clipboard_manager/PROJECT.md` for user-level behavior and setup, then come back here for internals.

---

## 1) High-Level Architecture

The app is a single-process desktop application built on **PySide6 (Qt6)**.

**Main building blocks**

- **Qt app + main window:** `clipboard_manager/main.py` creates `QApplication`, applies the global QSS theme, and launches `ClipboardManagerWindow`.
- **Main window orchestration:** `clipboard_manager/ui/main_window.py` owns:
  - the Qt clipboard integration (primary source of clipboard events)
  - the database object
  - the sidebar list, preview pane, metadata bar
  - tray behavior, shortcuts, actions, cleanup timer
- **Persistence layer:** `clipboard_manager/database.py` handles SQLite I/O and ordering.
- **Data model + derived fields:** `clipboard_manager/models.py` defines `ClipboardEntry` and auto-derived UI fields (title/snippet/hex/html preview).
- **Content analysis helpers:** `clipboard_manager/clipboard_listener.py` contains `ClipboardAnalyzer` (used even though polling is no longer the primary capture mechanism).
- **UI components:**
  - `clipboard_manager/ui/sidebar.py` (search + list)
  - `clipboard_manager/ui/preview_pane.py` (Text/Hex/Image/Web preview and editing)
  - `clipboard_manager/ui/metadata_bar.py`, `clipboard_manager/ui/context_menu.py`, `clipboard_manager/ui/settings_dialog.py`, etc.

**Important design decision**

Clipboard capture is implemented using **Qt’s clipboard notifications** (`QClipboard.dataChanged`) in `ClipboardManagerWindow`, not via polling. Polling code still exists (`ClipboardListener`) but is not the primary path.

---

## 2) End-to-End Data Flow (Clipboard → DB → UI)

### Step A — Clipboard event arrives (Qt)

File: `clipboard_manager/ui/main_window.py`

1. `QApplication.clipboard().dataChanged` triggers `_on_qt_clipboard_changed()`.
2. The handler reads `QMimeData`:
   - If `hasImage()` → encode the image as **PNG bytes**, then **base64**, then store as a **data URL** string like `data:image/png;base64,...`
   - Else if `hasUrls()` → store the first URL as a string
   - Else if `hasText()` → store the text as a string
3. If content is empty/whitespace, it’s ignored.

### Step B — De-duplication and history write

File: `clipboard_manager/ui/main_window.py`

1. `_on_clipboard_change(content)` runs a dedupe check: `Database.entry_exists(content)`.
2. If it already exists:
   - the app increments `copy_count` (instead of creating a duplicate entry)
   - refreshes UI for that entry
3. If it’s new:
   - the app detects a “source app” (best-effort) via `xdotool` (X11; may fail on Wayland)
   - `ClipboardAnalyzer.create_entry(content, source_app)` constructs a `ClipboardEntry`
   - `Database.add_entry(entry)` inserts it into SQLite and returns a new `id`
   - the sidebar is updated and the preview is refreshed

### Step C — UI render and derived views

- Sidebar list uses `entry.title`, `entry.snippet`, `entry.copy_count`, `entry.created_at`.
- Preview pane shows:
  - **Text View:** formatted content, syntax-highlighted when detected as code
  - **Hex View:** a hex dump for *text* entries (images are intentionally hidden here)
  - **Image View:** decodes and displays images from the data URL
  - **Web View:** optional (only if `PySide6-WebEngine` is installed)

---

## 3) Clipboard Capture Internals (Why It’s Stable)

### 3.1 Qt clipboard vs polling (Wayland friendliness)

The stable path is Qt’s clipboard change signals:

- No external binaries required for capture (unlike `xclip` / `wl-clipboard`).
- Better behavior on Wayland than “poll every N ms” approaches.

### 3.2 Preventing “self-copy feedback loops”

When the app copies an entry back into the system clipboard (copy/paste actions), the clipboard change signal would normally fire again and the app would re-add its own content as a new entry.

Implemented solution:

- File: `clipboard_manager/ui/main_window.py`
- Field: `self._ignore_clipboard_events`
- Behavior:
  - `_set_clipboard_from_entry()` sets `_ignore_clipboard_events = 1`
  - `_on_qt_clipboard_changed()` checks this counter and returns early once

This prevents duplication and keeps the history stable.

---

## 4) Persistence Layer (SQLite) Details

### 4.1 DB location

Default DB path:

- `~/.config/clipboard_manager/clipboard.db`

### 4.2 Schema highlights

Table: `clipboard_entries`

Key columns:

- `content` (TEXT): full clipboard content (including image data URLs)
- `content_type` (TEXT): human-readable enum value, e.g. `Plain Text`, `Image`
- `title`, `snippet`: UI-friendly derived strings
- `copy_count`: increments on duplicates and copy actions
- `is_pinned`, `is_favorite`
- `hex_data`: stored for text entries; avoided for image entries
- `html_preview`: currently used mainly for link cards / optional web preview
- timestamps: `created_at`, `modified_at` (ISO format strings)

### 4.3 How “duplicate copies” are handled (no DB spam)

File: `clipboard_manager/ui/main_window.py`

When clipboard content arrives, `_on_clipboard_change(content)` checks:

- `existing_id = Database.entry_exists(content)`

If it exists, the app does **not** insert a new row. Instead it:

- increments `copy_count` via `Database.increment_copy_count(existing_id)`
- refreshes the UI for that item

This keeps the database stable and prevents history spam when you repeatedly copy the same text/code.

### 4.3 Stable ordering (fixes “random reorder”)

The `get_all_entries()` query enforces stable ordering even when timestamps match:

- `ORDER BY is_pinned DESC, created_at DESC, id DESC`

This prevents jitter in the list when many items are created quickly (for example rapid screenshots).

### 4.4 Thread-local connections (basic concurrency hygiene)

File: `clipboard_manager/database.py`

- `Database` uses `threading.local()` and opens an SQLite connection per thread (`check_same_thread=False`).
- This reduces risk of cross-thread connection misuse when background tasks (like cleanup) run.

### 4.5 Cleanup / retention

- `Database.cleanup_old_entries(days=60)` deletes old entries (excluding pinned items).
- The main window schedules cleanup via a `QTimer` (currently runs hourly) and executes deletion in a `QThread` worker (`CleanupWorker`) to avoid UI freezes.

---

## 5) Model Layer (Derived Fields & Normalization)

File: `clipboard_manager/models.py`

`ClipboardEntry` is responsible for producing UI-friendly fields so the UI doesn’t have to “guess” formatting rules.

### 5.1 Content type detection

`ClipboardEntry.detect_content_type()` uses heuristics:

- URLs → `LINK`
- Code indicators (keywords, braces, operators, multi-line heuristics) → `CODE`
- `data:image/...` or image-ish URL suffixes → `IMAGE`
- multi-line long text → `NOTE`
- else → `TEXT`

### 5.2 Image normalization (critical for RAM/UI stability)

Images are stored as base64 data URLs (large strings). Two important stability behaviors exist:

1. **Generated title/snippet for images**
   - Title becomes `Image (PNG)` (based on mime)
   - Snippet becomes `Copied image • ~NN KB`
   - This prevents the sidebar from trying to display base64 text.
2. **No hex generation for images**
   - `hex_data` is empty for images
   - Avoids huge hex strings (which would bloat DB size and RAM while rendering)

Additionally, `from_row()` re-normalizes older DB rows in case images were saved before the image-specific title/snippet behavior existed.

---

## 6) UI Internals

### 6.1 Sidebar list (preventing “layout explosions”)

File: `clipboard_manager/ui/sidebar.py`

Stability measures:

- Each item keeps “full” title/snippet (`_full_title`, `_full_snippet`) but displays an **elided** version based on available width.
- This prevents a single long unbroken string (base64, minified JSON, long URLs) from forcing the widget to expand or degrade layout performance.

### 6.2 Preview pane tabs

File: `clipboard_manager/ui/preview_pane.py`

Tabs:

- Text View (syntax highlighting via Pygments → Qt `QSyntaxHighlighter`)
- Hex View (pretty offset/hex/ascii dump)
- Image View (decodes data URL to `QPixmap`, scales to available space)
- Web View (optional: only if `PySide6-WebEngine` is importable)

Image behavior:

- The preview caches the decoded image pixmap in `self._image_original`.
- On resize, the pixmap is re-scaled from this original.

Editing behavior:

- Editing is enabled in the preview; when saved, the entry is updated in DB and sidebar is refreshed.

### 6.3 Tray + “paste to active app”

File: `clipboard_manager/ui/main_window.py`

- Uses `QSystemTrayIcon` for show/hide/quit actions.
- “Paste to active app” uses `xdotool` to send `Ctrl+V` to the active window after copying content.

Notes:

- `xdotool` is X11-oriented and may not work consistently on Wayland.
- Clipboard capture itself does not require `xdotool`, but source app detection and paste-to-active do.

---

## 7) RAM Usage: Where It Comes From (and What We Already Did to Reduce It)

### 7.1 The biggest RAM driver: images as base64

The app stores images in DB as:

- PNG bytes → base64 string → `data:image/png;base64,...`

This is convenient and portable, but base64 has overhead:

- base64 expands data by roughly **~33%** compared to raw bytes
- in Python, large strings also add interpreter/object overhead

When the UI loads entries:

- the sidebar loads metadata for *every entry* (title/snippet/counters)
- image entries do **not** decode their base64 until selected (preview time)

### 7.2 Preventing “render huge strings everywhere”

Already implemented stabilizers:

- Image entries show a short title/snippet (never base64) in `models.py`.
- Sidebar elides long strings in `ui/sidebar.py` to protect layout/paint time.
- Hex generation for images is disabled (both when creating entries and when reading old rows).

### 7.3 Preview pixmap caching (tradeoff)

The preview stores the decoded `QPixmap` in memory for the *currently selected* image (`_image_original`) so resizing the window doesn’t repeatedly decode base64. This improves UI smoothness but means:

- selecting a very large image can temporarily increase RAM (decoded pixmap in memory)
- selecting a different entry releases the reference and allows GC/Qt to reclaim later

### 7.4 DB retention reduces growth over time

The cleanup worker periodically deletes old entries (except pinned). This limits:

- database size on disk
- total number of rows loaded into UI lists

### 7.5 Additional RAM notes (current behavior)

- `Database.get_all_entries()` returns *all entries* (and `Sidebar.update_entries()` builds widgets for them). If history becomes very large, UI widget count becomes a memory/CPU issue.
- There is a setting placeholder `max_history`, but it is not currently enforced at query level.

---

## 8) Stability Features Already Implemented (Checklist)

Clipboard & history stability:

- Qt clipboard capture (event-driven, Wayland-friendly path)
- “Ignore next clipboard event” guard when the app sets clipboard itself
- De-duplication by exact `content` match + `copy_count` increment

UI stability:

- Stable SQL ordering (`created_at` + `id` tie-breaker)
- Sidebar text eliding to avoid long-string layout issues
- Image content hidden in Text/Hex views and shown only in Image View
- Optional WebEngine import with a safe fallback UI

Performance & responsiveness:

- Cleanup runs in a background `QThread`
- DB indices on `created_at` and `content_type`

---

## 9) Known Limitations / Future Hardening (Not Implemented Yet)

These are useful next improvements if you want even better RAM behavior and stability:

- **Enforce `max_history`:** delete oldest unpinned entries beyond a limit at insert time, or add `LIMIT` in list queries.
- **Image storage strategy:** store images as files on disk and store only file paths in SQLite (dramatically reduces DB row size and RAM churn).
- **Pagination/virtualization:** replace “one QWidget per entry” with a Qt item model (e.g., `QAbstractListModel` + `QListView`) for large histories.
- **Wayland “paste to active” / “source app detection”:** `xdotool` is unreliable on Wayland; consider portal APIs or compositor-specific methods.
- **Config persistence:** settings are currently in-memory; they are not written to a config file yet.

---

## 10) Text Handling: Decoding, Normalization, and “Smart Copy”

This section explains how text/code is read from the clipboard, stored, and copied back out while preserving structure.

### 10.1 How text is read (“decoding”)

File: `clipboard_manager/ui/main_window.py`

For non-image content, the clipboard handler reads from `QMimeData` in this order:

- `mime.hasUrls()` → uses `mime.urls()[0].toString()`
- `mime.hasText()` → uses `mime.text()`

Important notes:

- Qt returns **Python `str` (Unicode)** for `mime.text()`. There is no manual byte decoding step here; Qt does the platform decoding.
- Newlines are preserved as part of the string. That’s what makes code blocks stay multi-line.
- If content becomes empty/whitespace after stripping, it’s ignored.

### 10.2 How text is stored (and what’s derived)

File: `clipboard_manager/models.py`

- The raw clipboard string is stored as-is in `ClipboardEntry.content` and saved to SQLite `content`.
- The model derives:
  - `title` (first line, clipped)
  - `snippet` (single-line summary, clipped)
  - `char_count` (length of content for text)
  - `hex_data` (UTF‑8 hex of the content) for non-image entries

Hex generation details:

- For text entries, `_generate_hex()` does `self.content.encode("utf-8").hex()`.
- If encoding fails for any reason, hex is left empty (safe fallback).

### 10.3 How copying works (text vs image)

File: `clipboard_manager/ui/main_window.py`

All “copy” actions route through `_set_clipboard_from_entry(entry)`.

Implemented behavior:

- **Images**
  - Stored in DB as `data:image/png;base64,...`
  - Copy path decodes base64 → loads into a `QImage` → calls `QClipboard.setImage(QImage)`
  - Result: pasting into other apps behaves like a real image (not base64 text).
- **Text / Links / Code**
  - Copy path uses `QClipboard.setText(entry.content)`
  - Result: pasting preserves the exact text including whitespace and newlines.

The “smart” part is that the app chooses the correct clipboard payload type:

- `setImage(...)` for image entries (preserves image structure)
- `setText(...)` for everything else (preserves text structure)

### 10.4 “Code structure preserved” (what that means here)

For code snippets, the app preserves structure by keeping the clipboard payload as **plain text** with:

- original whitespace
- original newlines
- original indentation

There is no reformatting step before copy. The database stores and returns the same string, so the pasted result matches what was captured.

What the app does *not* do (currently):

- It does not write HTML/Rich Text to the clipboard for syntax coloring.
- It does not preserve language metadata in the clipboard payload (only in `content_type`/tags for UI).

### 10.5 Editing and re-copying

File: `clipboard_manager/ui/preview_pane.py` + `clipboard_manager/ui/main_window.py`

- When editing is enabled, the preview editor becomes writable.
- Pressing Save updates the entry `content` in memory and persists it via `Database.update_entry(...)`.
- After that, copying uses the updated content exactly as stored.

