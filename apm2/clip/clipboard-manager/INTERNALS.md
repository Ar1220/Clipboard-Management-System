# Quick Clipboard  — Internals & Stability Notes

This document explains how the `clip/clipboard-manager` project works internally, what has been implemented to keep it stable (not just fast), and how/why RAM usage may rise and fall during normal use.

Scope: this is based on the current code under `src/clipboard_manager/` and the on-disk data under `~/.clipboard-manager/`.

---

## 1) High-level Architecture

The application is a single long-running Qt process (PySide6) with:

- A **system tray** icon + menu.
- A **frameless Qt Widgets window** that can be shown/hidden near the cursor.
- A **clipboard monitor** that observes the system clipboard for text and image changes.
- A **local JSON + files** persistence layer (no server).

Main modules:

- `src/clipboard_manager/main.py`: process entrypoint, single-instance IPC, tray wiring.
- `src/clipboard_manager/app.py`: UI (window, tabs, cards) + connects monitor → storage → UI refresh.
- `src/clipboard_manager/clipboard_monitor.py`: clipboard watcher (signal + polling fallback), dedup/hashing, suppression of self-triggered events.
- `src/clipboard_manager/storage.py`: persistence, retention rules, trimming, image cleanup.
- `src/clipboard_manager/text_utils.py`: lightweight “type detection” + HTML→text fallback.

---

## 2) Process Model: “Single Instance” + Fast Hotkey Path

Problem being solved:

- If a global hotkey (e.g. Super+V) launches the app repeatedly, spawning a new full Qt app each time wastes RAM/CPU and can become unstable.

Implementation:

- The first instance creates a **Unix domain socket** at `~/.clipboard-manager/ipc.sock` and listens for short messages (`SHOW`, `TOGGLE`, `BACKGROUND`). See `src/clipboard_manager/main.py`.
- Future invocations take a **fast path**:
  - They do *not* import Qt.
  - They try to connect to the socket with a very small timeout (default ~30ms) and send the requested action.
  - If that succeeds, the new process exits immediately.

Why this improves stability:

- Prevents “many instances” (RAM growth, multiple monitors fighting over clipboard events, multiple tray icons).
- Keeps hotkey response snappy by avoiding heavy imports for the common path.

Cleanup behavior:

- On app exit, the IPC socket is closed and `ipc.sock` is removed best-effort.

---

## 3) Clipboard Monitoring (Text + Images) — How It Works

### 3.1 Data sources

The monitor uses two mechanisms in `src/clipboard_manager/clipboard_monitor.py`:

1. **Qt clipboard change signal**: `QClipboard.dataChanged`
2. **Polling fallback**: a `QTimer` running every 250ms

Why both:

- On some Wayland compositors / setups, clipboard signals can be unreliable when the app is unfocused.
- Polling ensures changes are still captured even if `dataChanged` doesn’t fire when expected.

### 3.2 Avoiding self-triggered event loops

When the user clicks an item inside the app, the app programmatically sets the system clipboard.
Without safeguards, this would cause the monitor to immediately see that “new” clipboard value and re-add it to history (or thrash the UI).

Implementation:

- `ClipboardMonitor.set_text()` / `set_image()` sets `_suppress_until = now + 0.35s`.
- While suppressed, the monitor updates its internal “last seen” state but does not emit new-item signals.

This reduces:

- Duplicate entries.
- UI churn (refresh loops).
- CPU spikes from repeated handling.

### 3.3 Text handling + “HTML-only” clipboard cases

Some apps populate clipboard data as HTML (or populate richer MIME data where plain text is empty). The monitor reads text more robustly than `QClipboard.text()` alone by:

- Checking `mimeData().text()` first.
- If that is empty, checking `mimeData().html()` and running a small tag-stripper (`html_to_text`) as a fallback.
- If both paths fail (or if `mimeData()` errors), falling back to `QClipboard.text()`.

Type classification:

- `text_utils.detect_type()` classifies items as `url`, `code`, or `text` using simple heuristics.

Text decoding rules (what “decoding” means here):

- Qt provides Python `str` values already decoded for `mime.text()` / `clipboard.text()`.
- When the IPC client sends actions, it encodes to UTF-8 with `errors="ignore"` (but that is for IPC messages like `SHOW`, not clipboard text).
- When we hash or persist clipboard text, we treat it as Unicode text and only use UTF-8 encoding for hashing (`errors="ignore"`) and for writing JSON (`ensure_ascii=False`).

Important limitation (intentional):

- `html_to_text()` is intentionally simple: it strips tags with a regex. It does not decode entities, preserve formatting, or handle complex HTML. This keeps dependencies minimal and avoids heavy parsing in the clipboard hot path.

### 3.4 Image handling (and why it’s careful)

Hashing images can be expensive (PNG encode + MD5), especially on a fast polling timer.
To avoid doing “expensive work every 250ms”, the monitor uses a two-step approach:

1. Compute a cheap **fingerprint**: width, height, format, and (when available) `sizeInBytes()`.
2. Only if the fingerprint changed (or the source is `signal` / `manual`) does it compute a full content hash by PNG-encoding and MD5 hashing.

This keeps the polling path light and prevents unnecessary CPU/RAM churn when the clipboard contains a large image.

Manual sync:

- `ClipboardMonitor.sync_now()` forces a read and emits signals if changed.
- The UI calls this when opening the window to better capture Wayland-delivered clipboard contents.

---

## 4) Storage & Retention: What’s on Disk and Why

Location:

- Data dir: `~/.clipboard-manager/`
- History JSON: `~/.clipboard-manager/history.json`
- Images: `~/.clipboard-manager/images/`

### 4.1 History shape

Items are stored as dictionaries with fields like:

- `id`: timestamp-based unique id
- `type`: `text` / `url` / `code` / `image`
- `content`: text or label like `Image 1920x1080`
- `timestamp`: seconds since epoch
- `pinned`: boolean
- `image_path`: path to image file (for `image` items)

### 4.2 Retention rules (stability + disk control)

In `src/clipboard_manager/storage.py`:

- `RETENTION_DAYS = 15`
- Unpinned items older than retention are pruned on load and before saves.
- Unpinned history is capped to **200 items**; pinned items are kept.

Disk cleanup:

- When pruning removes image items, it also deletes the corresponding image files if they are no longer referenced.
- Deletion is guarded to only delete files under `~/.clipboard-manager/images/` (best-effort safety check).

Corrupt JSON tolerance:

- If `history.json` can’t be parsed, storage falls back to defaults instead of crashing the app.

Dedup behavior:

- `add_item()` computes a small MD5-based hash; if an item with the same hash already exists, the code bumps its timestamp instead of duplicating it.

### 4.3 “Database” model (it’s JSON + files)

This project does not use SQLite; the “database” is:

- A single JSON file (`history.json`) containing all history metadata.
- A folder of image files referenced by that JSON.

Read/write pattern:

- On startup, `Storage.__init__()` loads the JSON into memory (`self._data`) and then prunes expired items.
- When new items are added, `Storage.add_item()` updates `self._data` and writes the whole JSON file back out via `_save()`.

What this means for stability:

- The entire dataset is bounded (retention + max 200 unpinned), so rewriting JSON remains fast and predictable.
- If the JSON is corrupted/unreadable, `_load()` returns defaults so the app continues to run instead of crashing.

Note:

- Writes are a straightforward overwrite of `history.json`. There is no explicit atomic temp-file + rename mechanism implemented right now.

---

## 5) UI Rendering Strategy (Responsiveness + Stability)

Key ideas implemented in `src/clipboard_manager/app.py`:

### 5.1 Deferred “open” refresh

When showing the window near the cursor (`show_near_cursor()`), the app:

- Shows the window immediately (so the compositor can paint it).
- Schedules the heavier refresh work on the next event-loop tick using `QTimer.singleShot(0, ...)`.

This reduces the chance of:

- “busy spinner” feeling on some desktop environments.
- Perceived freezes during window open.

### 5.2 Incremental clipboard list building

The clipboard tab can show up to 200 unpinned + pinned items.
Building too many widget cards in one pass can freeze the UI.

Implementation:

- The clipboard list is added in **batches** (default batch size ~28).
- Each batch schedules the next via `QTimer.singleShot(0, ...)`.
- A generation counter (`_clipboard_build_gen`) cancels old in-flight builds when the view refreshes (prevents racey double-builds).

### 5.3 Image thumbnails: avoid full-res decode on UI thread

When rendering an image card:

- Uses `QImageReader` with `setScaledSize(QSize(340, 180))` to avoid decoding full resolution.
- Rounds the pixmap and stores it in `QPixmapCache` under a stable key `thumb::<path>`.

This reduces:

- Memory spikes (full-resolution decode).
- Repeated decode cost while scrolling or reopening the window.

---

## 6) What’s Already Implemented Specifically for Stability

These are concrete “stability” choices present in code today:

- Single-instance IPC (`ipc.sock`) to prevent multiple Qt processes.
- Tiny-timeout IPC client path (hotkey-friendly) to avoid hangs when no server is present.
- Clipboard monitor suppression window to avoid self-triggered loops.
- Wayland resilience: signal + polling fallback; plus manual `sync_now()` on open.
- Image monitoring avoids expensive hashing on every poll via fingerprint gating.
- JSON load is tolerant to errors (fallback defaults instead of crashing).
- Retention + trimming keep history bounded (15-day retention, 200 unpinned cap).
- Image file cleanup prevents disk growth from stale images.
- Incremental widget creation prevents UI stalls/freezes for large history lists.
- Thumbnail scaling + pixmap caching to avoid repeated heavy image decode work.

---

## 7) RAM / Memory Behavior (Why It Goes Up, Why It Might Not “Go Down” Immediately)

### 7.1 Where RAM is used

Typical sources of memory use in this app:

- Qt Widgets and layouts (cards, labels, buttons).
- In-memory copies of clipboard text.
- `QImage` / `QPixmap` objects (especially when handling images).
- `QPixmapCache` holding thumbnails for faster UI rendering.
- Python object overhead / JSON history data loaded into memory.

### 7.2 Why RAM might spike

Common cases that cause spikes:

- Copying a large image to the clipboard:
  - The monitor may PNG-encode it to compute a hash (when needed).
  - The app saves it to disk and later reads scaled thumbnails for UI cards.
- Rapid clipboard activity causing frequent refreshes (especially if many items are added quickly).

### 7.3 Why RAM doesn’t always drop in system monitors

Even after widgets are removed or images are released, you may not see RAM drop immediately because:

- Qt and Python memory allocators often keep freed memory in process pools for reuse (it’s “available to the app”, but not returned to the OS immediately).
- `QPixmapCache` intentionally keeps cached thumbnails for performance.

This is normal for GUI apps: stable behavior is more about avoiding unbounded growth than forcing the OS-reported RSS to constantly go down.

### 7.4 What the code does to keep memory bounded

Already implemented:

- History size is bounded (unpinned <= 200, plus pinned).
- Image cards decode scaled thumbnails, not full-res images.
- Clipboard tab builds widgets in batches, reducing peak UI churn.
- Stale images are cleaned from disk when pruned.

Not currently implemented (good future ideas, but not present today):

- Explicit `QPixmapCache.setCacheLimit(...)` tuning based on expected usage.
- A background worker thread for expensive image hashing or disk writes.
- A dedicated “max image size” policy (e.g., downscale at capture time).

---

## 8) Debugging / Diagnostics

Tracing open-time:

- Set `CLIPBOARD_MANAGER_TRACE=1` to print timing for `show_near_cursor()` deferred work.

What to check if “stability” feels off:

- Multiple instances: if `~/.clipboard-manager/ipc.sock` is stale (crash), the next launch should unlink it best-effort; if not, delete it manually and relaunch.
- Disk growth: check `~/.clipboard-manager/images/` size and whether pruning is happening (retention = 15 days).
- Clipboard storms: if an external program is rapidly changing clipboard content, polling will pick it up; consider increasing the poll interval if needed.

---

## 9) Quick Reference (Files to Read First)

- `src/clipboard_manager/main.py`: startup + IPC + tray
- `src/clipboard_manager/clipboard_monitor.py`: clipboard event model and dedup
- `src/clipboard_manager/storage.py`: retention/trimming and disk layout
- `src/clipboard_manager/app.py`: UI performance techniques (defer + batch + thumbnails)

---

## 10) Copying From History (“Intelligent Copy”) — How Text Is Put Back on the Clipboard

There are two “copy back” flows in `src/clipboard_manager/app.py`:

1) Clicking an item card in the Clipboard tab

- The UI finds the selected item by `id`.
- If it’s an image item, it loads the image from disk (`QImage(image_path)`) and calls `ClipboardMonitor.set_image(img)`.
- Otherwise it calls `ClipboardMonitor.set_text(content)`.

2) Clicking an emoji or snippet

- Emojis/snippets call `_copy_text(text)` which calls `ClipboardMonitor.set_text(text)` and hides the window.

Why this is “intelligent” (stability-focused):

- Clipboard writes go through `ClipboardMonitor.set_text()` / `set_image()` rather than writing directly to the clipboard in random places.
- These setters activate the suppression window (`_suppress_until`) so the monitor does not immediately re-ingest the content it just wrote.
- After copying, the UI hides itself (and briefly “flashes” as feedback) to reduce accidental double-copies and to match expected clipboard picker behavior.

What is not implemented:

- Rich text / HTML copy-back. The app currently copies back plain text for text items. (The monitor *reads* HTML-only clipboard formats by stripping tags, but it does not *write* HTML back.)

