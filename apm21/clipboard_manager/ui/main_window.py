"""
Main Window - Integrates sidebar, preview pane, metadata bar
"""
import sys
import os
import subprocess
from datetime import datetime, timedelta

from PySide6.QtWidgets import (
    QMainWindow, QWidget, QHBoxLayout, QVBoxLayout,
    QSplitter, QApplication, QMessageBox, QLabel, QSystemTrayIcon, QMenu, QFrame, QGraphicsDropShadowEffect
)
from PySide6.QtCore import Qt, QThread, Signal, QTimer, QSize, QBuffer, QByteArray, QIODevice
from PySide6.QtGui import QIcon, QKeySequence, QShortcut, QAction, QFont, QImage, QColor, QPainterPath, QRegion

# Add parent to path for imports (when running from different working dir)
_current_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _current_dir not in sys.path:
    sys.path.insert(0, _current_dir)

from models import ClipboardEntry, ContentType
from database import Database
from clipboard_listener import ClipboardListener, ClipboardAnalyzer
from styles import get_stylesheet, COLORS
from ui.sidebar import Sidebar
from ui.preview_pane import PreviewPane
from ui.metadata_bar import MetadataBar
from ui.context_menu import EntryContextMenu, GlobalContextMenu
from ui.settings_dialog import SettingsDialog, ConfirmDialog


class CleanupWorker(QThread):
    """Background worker for database cleanup tasks"""
    finished_cleanup = Signal(int)
    
    def __init__(self, db: Database, retention_days: int = 60):
        super().__init__()
        self.db = db
        self.retention_days = retention_days
    
    def run(self):
        deleted = self.db.cleanup_old_entries(self.retention_days)
        self.finished_cleanup.emit(deleted)

class RoundedClipFrame(QFrame):
    def __init__(self, radius_px: int, parent: QWidget | None = None):
        super().__init__(parent)
        self._radius_px = radius_px
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        # Ensure child widgets are clipped to rounded corners (QSS border-radius does not clip).
        rect = self.rect()
        if rect.isNull():
            return

        path = QPainterPath()
        # Slight inset helps avoid 1px artifacts on some platforms.
        path.addRoundedRect(rect.adjusted(0, 0, -1, -1), self._radius_px, self._radius_px)
        self.setMask(QRegion(path.toFillPolygon().toPolygon()))


class ClipboardManagerWindow(QMainWindow):
    """Main application window"""
    
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Clipboard Manager")
        self.setMinimumSize(1000, 650)
        self.resize(1100, 700)
        
        # Apply dark theme
        self.setStyleSheet(get_stylesheet())
        
        # Initialize database
        self.db = Database()
        
        # App settings
        self.settings = {
            'retention_days': 60,
            'show_on_startup': True,
            'minimize_to_tray': True,
            'global_hotkey': 'Alt+V',
            'auto_detect_code': True,
            'max_history': 1000,
        }
        
        # State
        self._current_entry = None
        self._editing = False
        self._ignore_clipboard_events = 0
        
        # Build UI
        self._setup_ui()
        self._setup_shortcuts()
        self._setup_tray()
        self._connect_signals()
        self._setup_clipboard_listener()
        
        # Daily cleanup timer
        self._setup_cleanup_timer()
        
        # Load existing entries
        self._load_entries()

    def showEvent(self, event):
        super().showEvent(event)
        # On some Linux desktop environments the window can appear briefly as "inactive"
        # (light decoration / border) before it receives focus. Nudge activation right
        # after show to avoid that transient flash.
        QTimer.singleShot(0, self._activate_window)

    def _activate_window(self):
        try:
            self.raise_()
            self.activateWindow()
        except Exception:
            pass

    def _setup_clipboard_listener(self):
        """
        Use Qt's clipboard notifications instead of polling.

        This is more reliable on Wayland and captures clipboard updates without depending on
        external tools like xclip/wl-clipboard.
        """
        self._qt_clipboard = QApplication.clipboard()
        self._qt_clipboard.dataChanged.connect(self._on_qt_clipboard_changed)

    def _on_qt_clipboard_changed(self):
        if self._ignore_clipboard_events > 0:
            self._ignore_clipboard_events -= 1
            return

        mime = self._qt_clipboard.mimeData()
        if not mime:
            return

        content: str | None = None

        if mime.hasImage():
            image = mime.imageData()
            try:
                # QMimeData may return QImage or QPixmap.
                if hasattr(image, "toImage"):
                    image = image.toImage()

                png_bytes = QByteArray()
                buffer = QBuffer(png_bytes)
                buffer.open(QIODevice.OpenModeFlag.WriteOnly)
                image.save(buffer, "PNG")
                buffer.close()
                b64 = bytes(png_bytes.toBase64()).decode("ascii")
                content = f"data:image/png;base64,{b64}"
            except Exception:
                content = None
        elif mime.hasUrls() and mime.urls():
            content = mime.urls()[0].toString()
        elif mime.hasText():
            content = mime.text()

        if not content or content.strip() == "":
            return

        self._on_clipboard_change(content)

    def _set_clipboard_from_entry(self, entry: ClipboardEntry):
        # Prevent a self-triggered clipboard update from being re-added as a new history item.
        self._ignore_clipboard_events = 1

        if entry.content_type == ContentType.IMAGE and entry.content.startswith("data:image/"):
            try:
                _, b64 = entry.content.split(",", 1)
                raw = QByteArray.fromBase64(b64.encode("ascii"))
                img = QImage()
                if img.loadFromData(raw):
                    self._qt_clipboard.setImage(img)
                    return
            except Exception:
                pass

        # Fallback (text / links / code)
        self._qt_clipboard.setText(entry.content)
    
    def _setup_ui(self):
        """Build the main UI layout"""
        central = QWidget()
        self.setCentralWidget(central)
        
        layout = QVBoxLayout(central)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(0)

        shadow_frame = QFrame()
        shadow_frame.setObjectName("shadowFrame")
        shadow_layout = QVBoxLayout(shadow_frame)
        shadow_layout.setContentsMargins(0, 0, 0, 0)
        shadow_layout.setSpacing(0)

        app_frame = RoundedClipFrame(radius_px=18)
        app_frame.setObjectName("appFrame")
        app_frame_layout = QVBoxLayout(app_frame)
        app_frame_layout.setContentsMargins(0, 0, 0, 0)
        app_frame_layout.setSpacing(0)

        shadow = QGraphicsDropShadowEffect(shadow_frame)
        shadow.setBlurRadius(28)
        shadow.setOffset(0, 10)
        shadow.setColor(QColor(0, 0, 0, 180))
        shadow_frame.setGraphicsEffect(shadow)
        
        # Main splitter
        splitter = QSplitter(Qt.Orientation.Horizontal)
        splitter.setHandleWidth(1)
        splitter.setStyleSheet(f"""
            QSplitter::handle {{
                background-color: {COLORS['border']};
            }}
        """)
        
        # Sidebar
        self.sidebar = Sidebar()
        splitter.addWidget(self.sidebar)
        
        # Right panel (preview + metadata)
        right_panel = QWidget()
        right_layout = QVBoxLayout(right_panel)
        right_layout.setContentsMargins(0, 0, 0, 0)
        right_layout.setSpacing(0)
        
        # Preview pane
        self.preview = PreviewPane()
        right_layout.addWidget(self.preview, 1)
        
        # Metadata bar
        self.metadata = MetadataBar()
        right_layout.addWidget(self.metadata)
        
        splitter.addWidget(right_panel)
        splitter.setSizes([360, 740])

        app_frame_layout.addWidget(splitter, 1)
        shadow_layout.addWidget(app_frame, 1)
        layout.addWidget(shadow_frame, 1)

        # Remove the default status bar (it creates a flat bottom strip and breaks rounded corners).
        status = self.statusBar()
        if status:
            status.hide()
            status.setSizeGripEnabled(False)
    
    def _setup_shortcuts(self):
        """Setup keyboard shortcuts"""
        # Ctrl+F - Focus search
        self.search_shortcut = QShortcut(QKeySequence("Ctrl+F"), self)
        self.search_shortcut.activated.connect(self.sidebar.focus_search)
        
        # Escape - Stop editing or clear search
        self.esc_shortcut = QShortcut(QKeySequence("Escape"), self)
        self.esc_shortcut.activated.connect(self._on_escape)
        
        # Delete - Delete current entry
        self.delete_shortcut = QShortcut(QKeySequence("Delete"), self)
        self.delete_shortcut.activated.connect(self._delete_current)
        
        # Ctrl+N - New (simulate)
        self.new_shortcut = QShortcut(QKeySequence("Ctrl+N"), self)
        self.new_shortcut.activated.connect(lambda: None)  # placeholder
    
    def _setup_tray(self):
        """Setup system tray icon"""
        # Create a simple tray icon (text-based since we don't have an icon file)
        self.tray_icon = QSystemTrayIcon(self)
        self.tray_icon.setToolTip("Clipboard Manager")
        
        # Create a simple icon from text
        tray_menu = QMenu(self)
        show_action = QAction("Show", self)
        show_action.triggered.connect(self.show)
        tray_menu.addAction(show_action)
        
        quit_action = QAction("Quit", self)
        quit_action.triggered.connect(self._quit_app)
        tray_menu.addAction(quit_action)
        
        self.tray_icon.setContextMenu(tray_menu)
        self.tray_icon.activated.connect(self._tray_activated)
    
    def _setup_cleanup_timer(self):
        """Setup timer for periodic cleanup"""
        self.cleanup_timer = QTimer(self)
        self.cleanup_timer.timeout.connect(self._run_cleanup)
        # Run every hour
        self.cleanup_timer.start(3600000)
    
    def _connect_signals(self):
        """Connect UI signals to handlers"""
        # Sidebar
        self.sidebar.entry_selected.connect(self._on_entry_selected)
        self.sidebar.entry_right_clicked.connect(self._on_entry_right_click)
        self.sidebar.action_delete_all.connect(self._on_delete_all)
        self.sidebar.action_settings.connect(self._on_settings)
        self.sidebar.search_changed.connect(self._on_search)

        # Preview
        self.preview.save_requested.connect(self._save_current_edit)
        
        # Context menu signals will be connected when menu is created
    
    def _load_entries(self):
        """Load entries from database"""
        entries = self.db.get_all_entries()
        self.sidebar.update_entries(entries)
        
        if entries:
            self._on_entry_selected(entries[0])
    
    def _on_clipboard_change(self, content: str):
        """Handle new clipboard content from listener"""
        if not content or content.strip() == "":
            return
        
        # Check if content already exists
        existing_id = self.db.entry_exists(content)
        if existing_id:
            # Increment copy count
            self.db.increment_copy_count(existing_id)
            # Refresh the item
            self._refresh_entry(existing_id)
            return
        
        # Create new entry
        source_app = self._detect_source_app()
        entry = ClipboardAnalyzer.create_entry(content, source_app)
        
        # Save to database
        entry_id = self.db.add_entry(entry)
        entry.id = entry_id
        
        # Add to sidebar
        self.sidebar.add_entry(entry, select=True)
        
        # Update preview
        self._on_entry_selected(entry)
    
    def _refresh_entry(self, entry_id: int):
        """Refresh a single entry in the UI"""
        entry = self.db.get_entry_by_id(entry_id)
        if entry:
            self.sidebar.update_entries(self.db.get_all_entries())
            if self._current_entry and self._current_entry.id == entry_id:
                self._on_entry_selected(entry)
    
    def _detect_source_app(self) -> str:
        """Try to detect the source application"""
        try:
            # Try using xdotool on X11
            result = subprocess.run(
                ['xdotool', 'getwindowfocus', 'getwindowname'],
                capture_output=True, text=True, timeout=2
            )
            if result.returncode == 0:
                return result.stdout.strip()
        except:
            pass
        
        # Fallback: check environment
        try:
            result = subprocess.run(
                ['ps', '-o', 'comm=', '-p', str(subprocess.check_output(
                    ['xdotool', 'getwindowfocus', 'getwindowpid']
                ).decode().strip())],
                capture_output=True, text=True, timeout=2
            )
            if result.returncode == 0:
                return result.stdout.strip()
        except:
            pass
        
        return "Unknown"
    
    def _on_entry_selected(self, entry: ClipboardEntry):
        """Handle entry selection from sidebar"""
        self._current_entry = entry
        self._editing = False
        self.preview.set_entry(entry)
        self.metadata.set_entry(entry)
    
    def _on_entry_right_click(self, entry: ClipboardEntry, global_pos):
        """Handle right-click on an entry"""
        self._current_entry = entry
        self.preview.set_entry(entry)
        self.metadata.set_entry(entry)
        self.sidebar.select_entry(entry.id)
        
        # Create and show context menu
        menu = EntryContextMenu(entry)
        menu.signals.paste_to_app.connect(self._paste_to_app)
        menu.signals.copy_to_clipboard.connect(lambda: self._copy_entry(entry))
        menu.signals.edit_content.connect(self._edit_content)
        menu.signals.add_to_favorites.connect(lambda: self._toggle_favorite(entry))
        menu.signals.delete_entry.connect(lambda: self._delete_entry(entry))
        menu.show_at(global_pos)
    
    def _on_search(self, text: str):
        """Handle search text change"""
        entries = self.db.get_all_entries(search_query=text)
        self.sidebar.update_entries(entries)
    
    def _paste_to_app(self):
        """Paste current entry to active application"""
        if not self._current_entry:
            return
        
        # Copy to clipboard
        self._set_clipboard_from_entry(self._current_entry)
        self.db.increment_copy_count(self._current_entry.id)
        
        # Minimize window
        self.hide()
        
        # Use xdotool to send Ctrl+V to active window
        try:
            subprocess.run(
                ['xdotool', 'key', '--clearmodifiers', 'ctrl+v'],
                timeout=5
            )
        except:
            pass
    
    def _copy_entry(self, entry: ClipboardEntry = None):
        """Copy entry content to clipboard"""
        if not entry:
            entry = self._current_entry
        if not entry:
            return
        
        self._set_clipboard_from_entry(entry)
        self.db.increment_copy_count(entry.id)
        self._refresh_entry(entry.id)
    
    def _edit_content(self):
        """Toggle editing mode for current entry"""
        if not self._current_entry:
            return
        
        if self._editing:
            self._save_current_edit()
        else:
            self._editing = True
            self.preview.enable_editing(True)

    def _save_current_edit(self):
        """Save edits from preview editor (invoked by Save button)."""
        if not self._editing or not self._current_entry:
            return

        new_content = self.preview.get_edited_content()
        if new_content != self._current_entry.content:
            self._current_entry.content = new_content
            self._current_entry.snippet = self._current_entry._generate_snippet()
            self._current_entry.char_count = len(new_content)
            self._current_entry.hex_data = self._current_entry._generate_hex()
            self.db.update_entry(self._current_entry)
            self.sidebar.update_entries(self.db.get_all_entries())

        self._editing = False
        self.preview.enable_editing(False)
    
    def _toggle_favorite(self, entry: ClipboardEntry):
        """Toggle favorite status"""
        new_status = self.db.toggle_favorite(entry.id)
        entry.is_favorite = new_status
        self.sidebar.update_entries(self.db.get_all_entries())
        self.metadata.set_entry(entry)
    
    def _toggle_pin(self, entry: ClipboardEntry = None):
        """Toggle pin status"""
        if not entry:
            entry = self._current_entry
        if not entry:
            return
        
        new_status = self.db.toggle_pin(entry.id)
        entry.is_pinned = new_status
        self.sidebar.update_entries(self.db.get_all_entries())
    
    def _delete_entry(self, entry: ClipboardEntry = None):
        """Delete an entry"""
        if not entry:
            entry = self._current_entry
        if not entry:
            return
        
        self.db.delete_entry(entry.id)
        self.sidebar.update_entries(self.db.get_all_entries())
        
        # Clear preview if deleted entry was selected
        entries = self.db.get_all_entries()
        if entries:
            self._on_entry_selected(entries[0])
        else:
            self._current_entry = None
            self.metadata.clear()
    
    def _delete_current(self):
        """Delete currently selected entry"""
        if self._current_entry:
            self._delete_entry(self._current_entry)
    
    def _on_delete_all(self):
        """Handle delete all action"""
        dialog = ConfirmDialog(
            "Delete All",
            "Are you sure you want to delete all clipboard history?\n\n"
            "Pinned items will be preserved.",
            self
        )
        if dialog.exec() == ConfirmDialog.DialogCode.Accepted:
            self.db.delete_all_entries()
            self.sidebar.update_entries([])
            self.metadata.clear()
            self._current_entry = None
    
    def _on_settings(self):
        """Open settings dialog"""
        dialog = SettingsDialog(self.settings, self)
        dialog.settings_saved.connect(self._apply_settings)
        dialog.exec()
    
    def _apply_settings(self, new_settings: dict):
        """Apply new settings"""
        self.settings.update(new_settings)
        # Could persist to config file here
    
    def _on_escape(self):
        """Handle escape key"""
        if self._editing:
            self._editing = False
            self.preview.enable_editing(False)
            if self._current_entry:
                self.preview.set_entry(self._current_entry)
        else:
            self.sidebar.search.clear()
    
    def _run_cleanup(self):
        """Run database cleanup"""
        worker = CleanupWorker(self.db, self.settings['retention_days'])
        worker.finished_cleanup.connect(lambda count: print(f"Cleanup: removed {count} old entries"))
        worker.start()
    
    def _tray_activated(self, reason):
        """Handle tray icon activation"""
        if reason == QSystemTrayIcon.ActivationReason.DoubleClick:
            if self.isVisible():
                self.hide()
            else:
                self.show()
                self.raise_()
                self.activateWindow()
    
    def closeEvent(self, event):
        """Handle window close"""
        if self.settings.get('minimize_to_tray', True) and self.tray_icon.isSystemTrayAvailable():
            self.hide()
            self.tray_icon.show()
            event.ignore()
        else:
            self._quit_app()
    
    def _quit_app(self):
        """Clean shutdown"""
        self.cleanup_timer.stop()
        QApplication.quit()
    
    def keyPressEvent(self, event):
        """Handle key navigation"""
        if event.key() == Qt.Key.Key_Up or event.key() == Qt.Key.Key_Down:
            # Navigate items
            entries = self.db.get_all_entries(search_query=self.sidebar.search.text())
            if not entries or not self._current_entry:
                return
            
            try:
                current_idx = next(i for i, e in enumerate(entries) if e.id == self._current_entry.id)
            except StopIteration:
                return
            
            if event.key() == Qt.Key.Key_Up and current_idx > 0:
                new_entry = entries[current_idx - 1]
            elif event.key() == Qt.Key.Key_Down and current_idx < len(entries) - 1:
                new_entry = entries[current_idx + 1]
            else:
                return
            
            self.sidebar.select_entry(new_entry.id)
            self._on_entry_selected(new_entry)
        else:
            super().keyPressEvent(event)
