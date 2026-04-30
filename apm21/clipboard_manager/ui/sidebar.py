"""
Sidebar Component - Search bar and clipboard item list
"""
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLineEdit, 
    QScrollArea, QPushButton, QLabel, QFrame, QMenu, QToolButton
)
from PySide6.QtCore import Qt, Signal, QSize
from PySide6.QtGui import QFont, QAction, QIcon, QFontMetrics

from models import ClipboardEntry, ContentType
from styles import COLORS
from ui.menu_items import add_destructive_row


class ClipboardItemWidget(QWidget):
    """Individual clipboard item card in the sidebar list"""
    
    clicked = Signal(object)  # emits the entry
    rightClicked = Signal(object, object)  # emits entry and global pos
    
    def __init__(self, entry: ClipboardEntry, parent=None):
        super().__init__(parent)
        self.entry = entry
        self._full_title = entry.title
        self._full_snippet = entry.snippet
        self._selected = False
        self.setObjectName("clipItem")
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setMinimumHeight(70)
        self.setMaximumHeight(90)
        
        self._setup_ui()
    
    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 8, 12, 8)
        layout.setSpacing(4)
        
        # Top row: Icon + Title + Pin/Star
        top_row = QHBoxLayout()
        top_row.setSpacing(8)
        
        # Type icon
        icon_map = {
            ContentType.CODE: "</>",
            ContentType.LINK: "\uD83D\uDD17",
            ContentType.IMAGE: "\uD83D\uDDBC",
            ContentType.NOTE: "\uD83D\uDCDD",
            ContentType.TEXT: "\uD83D\uDCCB",
        }
        self.icon_label = QLabel(icon_map.get(self.entry.content_type, "\uD83D\uDCCB"))
        self.icon_label.setObjectName("typeIcon")
        self.icon_label.setFont(QFont("monospace", 12))
        top_row.addWidget(self.icon_label)
        
        # Title
        self.title_label = QLabel(self.entry.title)
        self.title_label.setObjectName("itemTitle")
        self.title_label.setFont(QFont("Inter", 13, QFont.Weight.DemiBold))
        self.title_label.setMinimumWidth(0)
        top_row.addWidget(self.title_label, 1)
        
        # Pin icon
        if self.entry.is_pinned:
            pin = QLabel("\U0001F4CC")
            pin.setObjectName("pinIcon")
            top_row.addWidget(pin)
        
        # Star icon
        if self.entry.is_favorite:
            star = QLabel("\u2B50")
            star.setObjectName("starIcon")
            top_row.addWidget(star)

        # 3-dots menu button (like the reference UI)
        self.more_btn = QToolButton()
        self.more_btn.setObjectName("moreButton")
        self.more_btn.setText("⋯")
        self.more_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.more_btn.setAutoRaise(True)
        self.more_btn.setToolTip("More")
        self.more_btn.clicked.connect(self._on_more_clicked)
        top_row.addWidget(self.more_btn)
        
        layout.addLayout(top_row)
        
        # Snippet
        self.snippet_label = QLabel(self.entry.snippet)
        self.snippet_label.setObjectName("itemSnippet")
        self.snippet_label.setWordWrap(False)
        self.snippet_label.setMinimumWidth(0)
        self.snippet_label.setStyleSheet(f"color: {COLORS['text_secondary']}; font-size: 12px;")
        layout.addWidget(self.snippet_label)
        
        # Bottom row: Copy count + timestamp
        bottom_row = QHBoxLayout()
        bottom_row.setSpacing(8)
        
        # Copy count badge
        badge_text = f"\uD83D\uDCCB {self.entry.copy_count}"
        self.badge = QLabel(f"{self.entry.copy_count}")
        self.badge.setObjectName("copyCountBadge")
        self.badge.setStyleSheet(f"""
            background-color: {COLORS['input_bg']};
            color: {COLORS['text_secondary']};
            border-radius: 4px;
            padding: 2px 8px;
            font-size: 11px;
        """)
        bottom_row.addWidget(self.badge)
        
        bottom_row.addStretch()
        
        # Timestamp
        time_str = self._format_time(self.entry.created_at)
        self.time_label = QLabel(time_str)
        self.time_label.setObjectName("itemMeta")
        self.time_label.setStyleSheet(f"color: {COLORS['text_muted']}; font-size: 11px;")
        bottom_row.addWidget(self.time_label)
        
        layout.addLayout(bottom_row)
        self._apply_elide()

    def _apply_elide(self):
        # Prevent long unbroken strings (like base64) from forcing the card to expand.
        padding = 90  # icon + menu + margins
        width = max(20, self.width() - padding)
        self.title_label.setText(QFontMetrics(self.title_label.font()).elidedText(self._full_title, Qt.TextElideMode.ElideRight, width))
        self.snippet_label.setText(QFontMetrics(self.snippet_label.font()).elidedText(self._full_snippet, Qt.TextElideMode.ElideRight, width))

    def resizeEvent(self, event):  # noqa: N802 (Qt API)
        self._apply_elide()
        return super().resizeEvent(event)
    
    def _format_time(self, dt) -> str:
        from datetime import datetime, timedelta
        now = datetime.now()
        
        if isinstance(dt, str):
            dt = datetime.fromisoformat(dt)
        
        diff = now - dt
        
        if diff < timedelta(hours=24):
            return dt.strftime("%H:%M")
        elif diff < timedelta(days=2):
            return "Yesterday"
        else:
            return dt.strftime("%b %d")
    
    def set_selected(self, selected: bool):
        self._selected = selected
        if selected:
            self.setStyleSheet(f"""
                #{self.objectName()} {{
                    background-color: {COLORS['card_hover']};
                    border: 1px solid {COLORS['accent']};
                    border-radius: 10px;
                }}
            """)
        else:
            self.setStyleSheet(f"""
                #{self.objectName()} {{
                    background-color: {COLORS['card']};
                    border: 1px solid transparent;
                    border-radius: 10px;
                }}
                #{self.objectName()}:hover {{
                    background-color: {COLORS['card_hover']};
                    border: 1px solid {COLORS['border_hover']};
                }}
            """)
    
    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.clicked.emit(self.entry)
        elif event.button() == Qt.MouseButton.RightButton:
            self.rightClicked.emit(self.entry, self.mapToGlobal(event.pos()))

    def _on_more_clicked(self):
        # Reuse the existing right-click signal so MainWindow shows the same menu/actions.
        pos = self.more_btn.mapToGlobal(self.more_btn.rect().bottomRight())
        self.rightClicked.emit(self.entry, pos)
    
    def update_entry(self, entry: ClipboardEntry):
        """Update the widget with new entry data"""
        self.entry = entry
        self._full_title = entry.title
        self._full_snippet = entry.snippet
        self._apply_elide()
        self.badge.setText(str(entry.copy_count))
        self.time_label.setText(self._format_time(entry.created_at))


class Sidebar(QWidget):
    """Left sidebar with search and clipboard list"""
    
    entry_selected = Signal(object)  # ClipboardEntry
    entry_right_clicked = Signal(object, object)  # entry, global_pos
    action_delete_all = Signal()
    action_settings = Signal()
    search_changed = Signal(str)
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("sidebar")
        self._items = []  # list of ClipboardItemWidget
        self._selected_id = None
        self._setup_ui()
    
    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        
        # Search bar
        search_container = QFrame()
        search_container.setObjectName("searchContainer")
        search_layout = QHBoxLayout(search_container)
        search_layout.setContentsMargins(14, 12, 14, 10)
        search_layout.setSpacing(10)

        search_pill = QFrame()
        search_pill.setObjectName("searchPill")
        search_pill_layout = QHBoxLayout(search_pill)
        search_pill_layout.setContentsMargins(12, 8, 12, 8)
        search_pill_layout.setSpacing(10)

        icon = QLabel("🔍")
        icon.setObjectName("searchIcon")
        icon.setFixedWidth(18)
        icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
        search_pill_layout.addWidget(icon)

        self.search = QLineEdit()
        self.search.setObjectName("searchInput")
        self.search.setPlaceholderText("Type to search...")
        self.search.setClearButtonEnabled(True)
        self.search.setFrame(False)
        self.search.textChanged.connect(self._on_search)
        search_pill_layout.addWidget(self.search, 1)

        search_layout.addWidget(search_pill, 1)
        layout.addWidget(search_container)
        
        # Scroll area for items
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.scroll.setStyleSheet("QScrollArea { border: none; background: transparent; }")
        
        # Container for items
        self.items_container = QWidget()
        self.items_layout = QVBoxLayout(self.items_container)
        self.items_layout.setContentsMargins(0, 4, 0, 4)
        self.items_layout.setSpacing(2)
        self.items_layout.addStretch()
        
        self.scroll.setWidget(self.items_container)
        layout.addWidget(self.scroll, 1)
        
        # Footer
        footer = QWidget()
        footer.setObjectName("sidebarFooter")
        footer_layout = QHBoxLayout(footer)
        footer_layout.setContentsMargins(12, 8, 12, 8)
        footer_layout.setSpacing(12)
        
        # Navigate shortcut hint
        nav_hint = QLabel("\u2197 Navigate")
        nav_hint.setObjectName("shortcutLabel")
        nav_hint.setStyleSheet(f"color: {COLORS['text_muted']}; font-size: 11px;")
        footer_layout.addWidget(nav_hint)
        
        # Paste shortcut hint
        paste_hint = QLabel("\u21B5 Paste")
        paste_hint.setObjectName("shortcutLabel")
        paste_hint.setStyleSheet(f"color: {COLORS['text_muted']}; font-size: 11px;")
        footer_layout.addWidget(paste_hint)
        
        footer_layout.addStretch()
        
        # Actions button
        self.actions_btn = QPushButton("\u2699  Actions")
        self.actions_btn.setObjectName("actionsButton")
        self.actions_btn.setStyleSheet(f"""
            QPushButton {{
                background-color: {COLORS['input_bg']};
                color: {COLORS['text']};
                border: 1px solid {COLORS['border_hover']};
                border-radius: 8px;
                padding: 8px 16px;
                font-size: 13px;
                font-weight: 500;
            }}
            QPushButton:hover {{
                background-color: {COLORS['border_hover']};
            }}
        """)
        self.actions_btn.setMenu(self._create_actions_menu())
        footer_layout.addWidget(self.actions_btn)
        
        layout.addWidget(footer)
    
    def _create_actions_menu(self) -> QMenu:
        menu = QMenu(self)
        menu.setStyleSheet(f"""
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
        """)
        
        add_destructive_row(
            menu,
            text="Delete All…",
            left_icon="\U0001F5D1",
            on_trigger=self.action_delete_all.emit,
        )
        
        menu.addSeparator()
        
        # Settings action
        settings_action = QAction("\u2699  Settings", self)
        settings_action.triggered.connect(self.action_settings.emit)
        menu.addAction(settings_action)
        
        return menu
    
    def _on_search(self, text: str):
        self.search_changed.emit(text)
    
    def add_entry(self, entry: ClipboardEntry, select: bool = False):
        """Add a new clipboard entry widget to the list"""
        item = ClipboardItemWidget(entry)
        item.clicked.connect(self._on_item_clicked)
        item.rightClicked.connect(self._on_item_right_clicked)
        
        # Insert at top (before stretch)
        self.items_layout.insertWidget(0, item)
        self._items.insert(0, item)
        
        if select:
            self.select_entry(entry.id)
    
    def update_entries(self, entries: list):
        """Refresh the list with entries"""
        # Clear existing items
        for item in self._items:
            self.items_layout.removeWidget(item)
            item.deleteLater()
        self._items.clear()
        
        # Add new items
        for entry in entries:
            item = ClipboardItemWidget(entry)
            item.clicked.connect(self._on_item_clicked)
            item.rightClicked.connect(self._on_item_right_clicked)
            self.items_layout.insertWidget(len(self._items), item)
            self._items.append(item)
            
            if self._selected_id == entry.id:
                item.set_selected(True)
    
    def select_entry(self, entry_id: int):
        """Select an entry by ID"""
        self._selected_id = entry_id
        for item in self._items:
            item.set_selected(item.entry.id == entry_id)
            if item.entry.id == entry_id:
                # Scroll to item
                self.scroll.ensureWidgetVisible(item)
    
    def _on_item_clicked(self, entry: ClipboardEntry):
        self._selected_id = entry.id
        for item in self._items:
            item.set_selected(item.entry.id == entry.id)
        self.entry_selected.emit(entry)
    
    def _on_item_right_clicked(self, entry: ClipboardEntry, global_pos):
        self.entry_right_clicked.emit(entry, global_pos)
    
    def get_selected_entry(self) -> ClipboardEntry:
        for item in self._items:
            if item.entry.id == self._selected_id:
                return item.entry
        return None
    
    def focus_search(self):
        """Focus the search bar"""
        self.search.setFocus()
        self.search.selectAll()
