"""
Context Menus - Right-click menu and global actions
"""
from PySide6.QtWidgets import QMenu
from PySide6.QtGui import QAction
from PySide6.QtCore import Qt, Signal, QObject
from PySide6.QtGui import QCursor

from models import ClipboardEntry
from styles import COLORS
from ui.menu_items import add_destructive_row


class EntryContextMenuSignals(QObject):
    paste_to_app = Signal()
    copy_to_clipboard = Signal()
    edit_content = Signal()
    add_to_favorites = Signal()
    delete_entry = Signal()


class EntryContextMenu(QMenu):
    """Right-click context menu for clipboard items"""
    
    def __init__(self, entry: ClipboardEntry, parent=None):
        super().__init__(parent)
        self.entry = entry
        self.signals = EntryContextMenuSignals()
        self._setup_menu()
    
    def _setup_menu(self):
        self.setStyleSheet(f"""
            QMenu {{
                background-color: {COLORS['input_bg']};
                border: 1px solid {COLORS['border_hover']};
                border-radius: 12px;
                padding: 8px;
            }}
            QMenu::item {{
                color: {COLORS['text']};
                padding: 8px 20px;
                border-radius: 10px;
            }}
            QMenu::item:selected {{
                background-color: {COLORS['border_hover']};
            }}
            QMenu::separator {{
                height: 1px;
                background-color: {COLORS['border_hover']};
                margin: 6px 12px;
            }}
            QMenu::icon {{
                padding-left: 10px;
            }}
        """)
        
        # Paste to Active App
        paste_action = QAction("\u2B90  Paste to Active App", self)
        paste_action.triggered.connect(self.signals.paste_to_app.emit)
        self.addAction(paste_action)
        
        # Copy to Clipboard
        copy_action = QAction("\u2398  Copy to Clipboard", self)
        copy_action.triggered.connect(self.signals.copy_to_clipboard.emit)
        self.addAction(copy_action)
        
        self.addSeparator()
        
        # Edit Content
        edit_action = QAction("\u270E  Edit Content...", self)
        edit_action.triggered.connect(self.signals.edit_content.emit)
        self.addAction(edit_action)
        
        # Add to Favorites
        fav_text = "\u2606  Remove from Favorites" if self.entry.is_favorite else "\u2B50  Add to Favorites"
        fav_action = QAction(fav_text, self)
        fav_action.triggered.connect(self.signals.add_to_favorites.emit)
        self.addAction(fav_action)
        
        self.addSeparator()
        
        # Delete (destructive row widget)
        add_destructive_row(
            self,
            text="Delete",
            left_icon="\U0001F5D1",
            on_trigger=self.signals.delete_entry.emit,
        )
    
    def show_at(self, global_pos):
        """Show menu at global position"""
        self.exec(global_pos)


class GlobalContextMenu(QMenu):
    """Global right-click menu for the window"""
    
    action_triggered = Signal(str)
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self._setup_menu()
    
    def _setup_menu(self):
        self.setStyleSheet(f"""
            QMenu {{
                background-color: {COLORS['input_bg']};
                border: 1px solid {COLORS['border_hover']};
                border-radius: 8px;
                padding: 6px;
            }}
            QMenu::item {{
                color: {COLORS['text']};
                padding: 8px 20px;
                border-radius: 6px;
            }}
            QMenu::item:selected {{
                background-color: {COLORS['border_hover']};
            }}
        """)
        
        actions = [
            ("\uD83D\uDCCC  Pin/Unpin", "pin"),
            ("\u2B50  Favorite", "favorite"),
            ("\u2398  Copy", "copy"),
            ("\U0001F5D1  Delete", "delete"),
        ]
        
        for text, key in actions:
            action = QAction(text, self)
            action.triggered.connect(lambda checked, k=key: self.action_triggered.emit(k))
            self.addAction(action)
    
    def show_at_cursor(self):
        self.exec(QCursor.pos())
