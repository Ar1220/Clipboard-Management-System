import os
import time
from pathlib import Path

from PySide6.QtCore import Qt, Signal, QSize, QTimer, QPoint, QRect, QPropertyAnimation, QEasingCurve, QEvent
from PySide6.QtGui import (
    QPainter, QColor, QFont, QPixmap, QImage,
    QCursor, QPainterPath, QPen, QFontMetrics,
    QIcon, QLinearGradient, QBrush, QImageReader, QPixmapCache
)
from PySide6.QtWidgets import (
    QApplication, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QLineEdit, QScrollArea, QPushButton,
    QFrame, QSizePolicy, QSystemTrayIcon, QMenu,
    QGraphicsDropShadowEffect, QSpacerItem, QGridLayout,
    QWidgetItem, QTextEdit
)

from clipboard_manager.storage import Storage
from clipboard_manager.clipboard_monitor import ClipboardMonitor


# ── Icon helper ──────────────────────────────────────────────────────────────

class Icon:
    """Draw minimal line icons with QPainter and return as QPixmap."""

    @staticmethod
    def pixmap(name: str, size: int = 20, color: str = "#ffffff") -> QPixmap:
        pm = QPixmap(size, size)
        pm.fill(Qt.transparent)
        painter = QPainter(pm)
        painter.setRenderHint(QPainter.Antialiasing, True)
        pen = QPen(QColor(color))
        pen.setWidthF(1.6)
        pen.setCapStyle(Qt.RoundCap)
        pen.setJoinStyle(Qt.RoundJoin)
        painter.setPen(pen)
        painter.setBrush(Qt.NoBrush)

        cx, cy = size // 2, size // 2
        r = size * 0.35

        if name == "close":
            margin = size * 0.25
            painter.drawLine(int(margin), int(margin), int(size - margin), int(size - margin))
            painter.drawLine(int(size - margin), int(margin), int(margin), int(size - margin))
        elif name == "clock":
            painter.drawEllipse(QPoint(int(cx), int(cy)), int(r), int(r))
            painter.drawLine(int(cx), int(cy), int(cx), int(cy - r * 0.6))
            painter.drawLine(int(cx), int(cy), int(cx + r * 0.5), int(cy))
        elif name == "smiley":
            painter.drawEllipse(QPoint(int(cx), int(cy)), int(r), int(r))
            eye = max(1, int(size * 0.06))
            painter.setBrush(QColor(color))
            painter.drawEllipse(QPoint(int(cx - r * 0.35), int(cy - r * 0.25)), eye, eye)
            painter.drawEllipse(QPoint(int(cx + r * 0.35), int(cy - r * 0.25)), eye, eye)
            painter.setBrush(Qt.NoBrush)
            path = QPainterPath()
            path.moveTo(int(cx - r * 0.4), int(cy + r * 0.1))
            path.quadTo(int(cx), int(cy + r * 0.7), int(cx + r * 0.4), int(cy + r * 0.1))
            painter.drawPath(path)
        elif name == "grid":
            g = r * 0.9
            gw = g / 2
            for row in range(2):
                for col in range(2):
                    x = int(cx - g + col * gw)
                    y = int(cy - g + row * gw)
                    painter.drawRect(x, y, int(gw - 2), int(gw - 2))
        elif name == "clipboard":
            w, h = int(r * 1.6), int(r * 2)
            x, y = int(cx - w / 2), int(cy - h / 2)
            painter.drawRoundedRect(x, y, w, h, 3, 3)
            clip_h = int(h * 0.25)
            painter.drawLine(x + int(w * 0.25), y, x + int(w * 0.25), y - clip_h + 3)
            painter.drawLine(x + int(w * 0.75), y, x + int(w * 0.75), y - clip_h + 3)
            painter.drawLine(x + int(w * 0.25), y - clip_h + 3, x + int(w * 0.75), y - clip_h + 3)
        elif name == "search":
            painter.drawEllipse(QPoint(int(cx - 1), int(cy - 1)), int(r * 0.8), int(r * 0.8))
            painter.drawLine(int(cx + r * 0.5), int(cy + r * 0.5), int(cx + r * 0.9), int(cy + r * 0.9))
        elif name == "link":
            ew = int(r * 0.5)
            ex = int(cx - ew * 0.3)
            painter.drawEllipse(QPoint(ex, int(cy)), ew, ew)
            painter.drawEllipse(QPoint(int(cx + ew * 0.3), int(cy)), ew, ew)
        elif name == "pin":
            painter.setBrush(QColor(color) if name.endswith("-filled") else Qt.NoBrush)
            # pin head
            painter.drawEllipse(QPoint(int(cx), int(cy - r * 0.3)), int(r * 0.35), int(r * 0.35))
            # pin stick
            painter.drawLine(int(cx), int(cy - r * 0.1), int(cx), int(cy + r * 0.6))
            # pin foot
            painter.drawLine(int(cx - r * 0.3), int(cy + r * 0.6), int(cx + r * 0.3), int(cy + r * 0.6))
        painter.end()
        return pm


# ── Styled widgets ───────────────────────────────────────────────────────────

class TabButton(QPushButton):
    def __init__(self, icon_name, tooltip, parent=None):
        super().__init__(parent)
        self.icon_name = icon_name
        self.setCheckable(True)
        self.setFixedSize(48, 44)
        self.setCursor(QCursor(Qt.PointingHandCursor))
        self.setStyleSheet("""
            QPushButton {
                background: transparent;
                border: none;
                border-bottom: 2px solid transparent;
                border-radius: 10px;
            }
            QPushButton:checked {
                border-bottom: 2px solid #0a84ff;
            }
            QPushButton:hover:!checked {
                background: #2c2c2e;
                border-bottom: 2px solid #636366;
            }
            QPushButton:checked:hover {
                background: #2c2c2e;
            }
        """)
        self.setToolTip(tooltip)

    def paintEvent(self, event):
        super().paintEvent(event)
        painter = QPainter(self)
        color = "#ffffff" if self.isChecked() else "#8e8e93"
        pm = Icon.pixmap(self.icon_name, 20, color)
        # Keep the icon visually centered while reserving a bit of space
        # at the bottom for the underline indicator.
        r = self.rect().adjusted(0, 0, 0, -4)
        x = r.x() + (r.width() - pm.width()) // 2
        y = r.y() + (r.height() - pm.height()) // 2
        painter.drawPixmap(x, y, pm)
        painter.end()


class PinButton(QPushButton):
    toggled_pin = Signal()

    def __init__(self, pinned=False, parent=None):
        super().__init__(parent)
        self._pinned = pinned
        self.setFixedSize(28, 28)
        self.setCursor(QCursor(Qt.PointingHandCursor))
        self.setStyleSheet("background: transparent; border: none;")
        self.setFont(QFont("Segoe UI Symbol", 14))
        self.clicked.connect(self._on_click)
        self._update_text()

    def _on_click(self):
        self._pinned = not self._pinned
        self._update_text()
        self.toggled_pin.emit()

    def _update_text(self):
        self.setText("\u2605" if self._pinned else "\u2606")  # ★ / ☆
        self.setStyleSheet(f"""
            QPushButton {{
                background: transparent;
                border: none;
                color: {'#0a84ff' if self._pinned else '#8e8e93'};
                font-size: 15px;
                padding: 0px;
            }}
            QPushButton:hover {{
                color: {'#0a84ff' if self._pinned else '#ffffff'};
            }}
        """)


class ClipItemCard(QFrame):
    activated = Signal(str)   # item id
    pin_toggled = Signal(str) # item id

    def __init__(self, item, storage, parent=None):
        super().__init__(parent)
        self.item = item
        self.storage = storage
        self.setObjectName("card")
        self.setCursor(QCursor(Qt.PointingHandCursor))
        self.setFrameShape(QFrame.StyledPanel)
        self.setStyleSheet("""
            QFrame#card {
                background-color: #2c2c2e;
                border: 1px solid #48484a;
                border-radius: 12px;
            }
            QFrame#card:hover {
                background-color: #3a3a3c;
                border: 1px solid #636366;
            }
        """)
        self._build()

    def _build(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 12, 8, 12)
        layout.setSpacing(6)

        # Content + pin row
        top = QHBoxLayout()
        top.setSpacing(6)
        top.setAlignment(Qt.AlignTop)

        item_type = self.item.get("type", "text")
        content = self.item.get("content", "")

        if item_type == "image" and self.item.get("image_path"):
            img_label = QLabel()
            path = self.item["image_path"]
            cache_key = f"thumb::{path}"
            pixmap = QPixmap()
            if not QPixmapCache.find(cache_key, pixmap):
                # Avoid decoding full-resolution images on the UI thread.
                reader = QImageReader(path)
                reader.setAutoTransform(True)
                target_size = QSize(340, 180)
                src_size = reader.size()
                if src_size.isValid():
                    scaled = QSize(src_size)
                    scaled.scale(target_size, Qt.KeepAspectRatio)
                    reader.setScaledSize(scaled)
                img = reader.read()
                if not img.isNull():
                    pixmap = QPixmap.fromImage(img)
                    pixmap = self._round_pixmap(pixmap, 8)
                    QPixmapCache.insert(cache_key, pixmap)
            if not pixmap.isNull():
                img_label.setPixmap(pixmap)
                img_label.setScaledContents(False)
            img_label.setStyleSheet("border-radius: 8px;")
            top.addWidget(img_label, 1, Qt.AlignLeft)
        elif item_type == "url":
            url_row = QHBoxLayout()
            url_row.setSpacing(6)
            link_lbl = QLabel()
            link_lbl.setPixmap(Icon.pixmap("link", 14, "#0a84ff"))
            url_row.addWidget(link_lbl, alignment=Qt.AlignTop)
            url_text = QLabel(f'<span style="color:#0a84ff; text-decoration:none;">{content}</span>')
            url_text.setTextFormat(Qt.RichText)
            url_text.setOpenExternalLinks(False)
            url_text.setWordWrap(True)
            url_text.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
            url_text.setStyleSheet("color: #0a84ff; font-size: 13px;")
            url_row.addWidget(url_text, 1)
            top.addLayout(url_row, 1)
        elif item_type == "code":
            code_widget = self._build_code_widget(content)
            code_widget.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
            top.addWidget(code_widget, 1)
        else:
            text = QLabel(content)
            text.setStyleSheet("color: #f4f4f5; font-size: 14px; line-height: 1.4;")
            text.setWordWrap(True)
            text.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
            top.addWidget(text, 1)

        pin = PinButton(pinned=self.item.get("pinned", False))
        pin.toggled_pin.connect(lambda: self.pin_toggled.emit(self.item["id"]))
        top.addWidget(pin, alignment=Qt.AlignTop | Qt.AlignRight)

        layout.addLayout(top)
        self.setLayout(layout)

    def _build_code_widget(self, content):
        container = QWidget()
        vlay = QVBoxLayout(container)
        vlay.setContentsMargins(0, 0, 0, 0)
        vlay.setSpacing(4)

        lines = content.splitlines()
        keywords = {"SELECT", "FROM", "WHERE", "INSERT", "UPDATE", "DELETE", "JOIN", "LEFT", "RIGHT", "INNER", "OUTER", "ON", "GROUP", "ORDER", "BY", "LIMIT", "OFFSET", "HAVING", "AND", "OR", "NOT", "NULL", "AS", "DISTINCT", "ALL", "UNION", "INTERSECT", "EXCEPT", "WITH", "CREATE", "TABLE", "DROP", "ALTER", "INDEX", "TRIGGER", "VIEW", "PRAGMA", "EXISTS", "BETWEEN", "LIKE", "IN", "IS", "CASE", "WHEN", "THEN", "ELSE", "END", "IF", "FOR", "WHILE", "LOOP", "DO", "BEGIN", "COMMIT", "ROLLBACK", "TRANSACTION", "DEFERRED", "IMMEDIATE", "EXCLUSIVE", "ATTACH", "DETACH", "DATABASE"}
        sql_keywords = {"SELECT", "FROM", "WHERE", "INSERT", "UPDATE", "DELETE", "JOIN", "GROUP", "ORDER", "LIMIT", "OFFSET", "HAVING", "AND", "OR", "NOT", "NULL", "AS", "DISTINCT", "CREATE", "TABLE", "DROP", "ALTER"}
        py_keywords = {"import", "from", "def", "class", "return", "if", "else", "elif", "for", "while", "try", "except", "finally", "with", "as", "lambda", "yield", "raise", "assert", "del", "global", "nonlocal", "pass", "break", "continue", "True", "False", "None", "and", "or", "not", "in", "is"}
        js_keywords = {"const", "let", "var", "function", "return", "if", "else", "for", "while", "try", "catch", "finally", "import", "export", "default", "class", "extends", "new", "this", "typeof", "instanceof", "void", "delete", "in", "of", "await", "async", "yield", "true", "false", "null", "undefined", "switch", "case", "break", "continue", "throw", "debugger"}

        for line in lines[:8]:
            stripped = line.strip()
            if not stripped:
                continue
            keyword = stripped.split()[0].upper() if stripped.split() else ""
            if keyword in keywords:
                lbl = QLabel(f'<span style="color:#0a84ff; font-family: \"JetBrains Mono\", \"Fira Code\", \"Consolas\", monospace; font-size: 13px;">{line}</span>')
            else:
                lbl = QLabel(f'<span style="color:#f4f4f5; font-family: \"JetBrains Mono\", \"Fira Code\", \"Consolas\", monospace; font-size: 13px;">{line}</span>')
            lbl.setTextFormat(Qt.RichText)
            lbl.setWordWrap(False)
            vlay.addWidget(lbl)

        if len(lines) > 8:
            more = QLabel(f"+{len(lines) - 8} more lines")
            more.setStyleSheet("color: #8e8e93; font-size: 11px;")
            vlay.addWidget(more)

        container.setStyleSheet("background: transparent;")
        return container

    def _round_pixmap(self, pixmap: QPixmap, radius: int):
        rounded = QPixmap(pixmap.size())
        rounded.fill(Qt.transparent)
        painter = QPainter(rounded)
        painter.setRenderHint(QPainter.Antialiasing)
        path = QPainterPath()
        path.addRoundedRect(0, 0, pixmap.width(), pixmap.height(), radius, radius)
        painter.setClipPath(path)
        painter.drawPixmap(0, 0, pixmap)
        painter.end()
        return rounded

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.activated.emit(self.item["id"])
        super().mousePressEvent(event)


class EmojiButton(QPushButton):
    def __init__(self, emoji, parent=None):
        super().__init__(emoji, parent)
        self.emoji = emoji
        self.setFixedSize(52, 52)
        self.setCursor(QCursor(Qt.PointingHandCursor))
        self.setStyleSheet("""
            QPushButton {
                background-color: #2c2c2e;
                border: 1px solid #48484a;
                border-radius: 12px;
                font-size: 22px;
                color: #f4f4f5;
            }
            QPushButton:hover {
                background-color: #3a3a3c;
                border: 1px solid #636366;
            }
            QPushButton:pressed {
                background-color: #48484a;
            }
        """)


class SectionHeader(QLabel):
    def __init__(self, text, parent=None):
        super().__init__(text, parent)
        # Use widget content margins instead of stylesheet margins to keep
        # spacing consistent across platforms/styles.
        self.setContentsMargins(0, 8, 0, 4)
        self.setStyleSheet("color: #8e8e93; font-size: 12px; font-weight: 500;")


# ── Main Window ──────────────────────────────────────────────────────────────

class ClipboardManagerWindow(QFrame):
    def __init__(self, storage: Storage, monitor: ClipboardMonitor):
        super().__init__()
        self.storage = storage
        self.monitor = monitor
        self.setObjectName("mainWindow")
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool)
        self.setAttribute(Qt.WA_TranslucentBackground)
        # Allow resize while keeping sensible bounds.
        # Default: slightly wider and less tall.
        self.resize(500, 560)
        self.setMinimumSize(420, 460)
        self.setMaximumSize(640, 780)

        self.drag_pos = None
        self._current_tab = 3  # Start on clipboard tab
        self._resize_edges = None
        self._ignore_deactivate_until = 0.0
        self._clipboard_build_gen = 0

        self._build_ui()
        self._apply_shadow()
        self._connect_monitor()

        # Keyboard shortcuts
        self.setFocusPolicy(Qt.StrongFocus)

    def event(self, event):
        # Auto-close when the window becomes inactive (Windows clipboard-like behavior).
        # This makes the global hotkey (e.g., Super+V) reliably reopen the UI.
        if event.type() == QEvent.WindowDeactivate and self.isVisible():
            # Some compositors briefly deactivate the window when initiating a system
            # move/resize for a frameless Qt.Tool window; don't treat that as "lost focus".
            if time.monotonic() < self._ignore_deactivate_until:
                return super().event(event)
            QTimer.singleShot(0, self.hide)
        return super().event(event)

    def _build_ui(self):
        # Root layout holds the rounded container
        root = QVBoxLayout(self)
        root.setContentsMargins(12, 12, 12, 12)
        root.setSpacing(0)

        # Inner container for rounded background
        self.container = QFrame()
        self.container.setObjectName("container")
        self.container.setStyleSheet("""
            QFrame#container {
                background-color: #1c1c1e;
                border-radius: 16px;
                border: 1px solid #3a3a3c;
            }
        """)
        c_layout = QVBoxLayout(self.container)
        c_layout.setContentsMargins(0, 0, 0, 0)
        c_layout.setSpacing(0)

        # ── Title bar (draggable) ──
        self.title_bar_widget = QFrame()
        self.title_bar_widget.setObjectName("titleBar")
        self.title_bar_widget.setStyleSheet("QFrame#titleBar { background: transparent; }")
        title_bar = QHBoxLayout(self.title_bar_widget)
        title_bar.setContentsMargins(16, 12, 16, 8)
        title_bar.setSpacing(8)

        self.title_lbl = QLabel("Emoji and more")
        self.title_lbl.setStyleSheet("color: #f4f4f5; font-size: 16px; font-weight: 600;")
        title_bar.addWidget(self.title_lbl)
        title_bar.addStretch()

        close_btn = QPushButton()
        close_btn.setFixedSize(28, 28)
        close_btn.setCursor(QCursor(Qt.PointingHandCursor))
        close_btn.setStyleSheet("""
            QPushButton {
                background: transparent;
                border: none;
                border-radius: 6px;
            }
            QPushButton:hover {
                background: #3a3a3c;
            }
        """)
        close_btn.setIcon(QIcon(Icon.pixmap("close", 16, "#8e8e93")))
        close_btn.clicked.connect(self.hide)
        title_bar.addWidget(close_btn)
        self.close_btn = close_btn

        c_layout.addWidget(self.title_bar_widget)
        # Dragging needs an event filter because child widgets (like QLabel)
        # often receive mouse events instead of the parent.
        self._drag_active = False
        self._drag_offset = QPoint()
        self.title_bar_widget.installEventFilter(self)
        self.title_lbl.installEventFilter(self)

        # ── Tab bar ──
        tab_bar = QHBoxLayout()
        tab_bar.setContentsMargins(12, 0, 12, 0)
        tab_bar.setSpacing(0)
        tab_bar.setAlignment(Qt.AlignLeft)

        self.tabs = []
        tab_defs = [
            ("clock", "Frequently used"),
            ("smiley", "Emojis"),
            ("grid", "Snippets"),
            ("clipboard", "Clipboard"),
        ]
        for idx, (icon, tooltip) in enumerate(tab_defs):
            btn = TabButton(icon, tooltip)
            btn.setChecked(idx == self._current_tab)
            btn.clicked.connect(lambda checked, i=idx: self._switch_tab(i))
            tab_bar.addWidget(btn)
            self.tabs.append(btn)

        c_layout.addLayout(tab_bar)

        # ── Separator ──
        sep = QFrame()
        sep.setFixedHeight(1)
        sep.setStyleSheet("background-color: #3a3a3c;")
        c_layout.addWidget(sep)

        # ── Content header row ──
        header_row = QHBoxLayout()
        header_row.setContentsMargins(16, 12, 16, 8)
        header_row.setSpacing(8)

        self.section_title = QLabel("Clipboard")
        self.section_title.setStyleSheet("color: #f4f4f5; font-size: 15px; font-weight: 600;")
        header_row.addWidget(self.section_title)
        header_row.addStretch()

        self.action_btn = QPushButton("Clear all")
        self.action_btn.setCursor(QCursor(Qt.PointingHandCursor))
        self.action_btn.setStyleSheet("""
            QPushButton {
                background: transparent;
                border: none;
                color: #8e8e93;
                font-size: 13px;
            }
            QPushButton:hover {
                color: #0a84ff;
            }
        """)
        self.action_btn.clicked.connect(self._clear_all)
        header_row.addWidget(self.action_btn)
        c_layout.addLayout(header_row)

        # ── Search bar (clipboard only) ──
        self.search_container = QFrame()
        self.search_container.setStyleSheet("""
            QFrame {
                background-color: #2c2c2e;
                border: 1px solid #48484a;
                border-radius: 8px;
            }
        """)
        search_layout = QHBoxLayout(self.search_container)
        search_layout.setContentsMargins(8, 4, 8, 4)
        search_layout.setSpacing(4)

        search_icon = QLabel()
        search_icon.setPixmap(Icon.pixmap("search", 14, "#8e8e93"))
        search_layout.addWidget(search_icon)

        self.search_edit = QLineEdit()
        self.search_edit.setPlaceholderText("Search clipboard history...")
        self.search_edit.setStyleSheet("""
            QLineEdit {
                background: transparent;
                color: #f4f4f5;
                border: none;
                padding: 4px;
                font-size: 14px;
            }
            QLineEdit::placeholder {
                color: #8e8e93;
            }
        """)
        self.search_edit.textChanged.connect(self._refresh_view)
        search_layout.addWidget(self.search_edit)
        # Wrap with margins
        search_wrapper = QWidget()
        sw_layout = QVBoxLayout(search_wrapper)
        sw_layout.setContentsMargins(16, 4, 16, 8)
        sw_layout.addWidget(self.search_container)
        c_layout.addWidget(search_wrapper)

        # ── Scrollable content ──
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setFrameShape(QFrame.NoFrame)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.scroll.setStyleSheet("""
            QScrollArea {
                background: transparent;
                border: none;
            }
            QScrollArea > QWidget {
                background: transparent;
            }
            QScrollBar:vertical {
                background: #1c1c1e;
                width: 6px;
                border-radius: 3px;
            }
            QScrollBar::handle:vertical {
                background: #48484a;
                border-radius: 3px;
                min-height: 30px;
            }
            QScrollBar::handle:vertical:hover {
                background: #636366;
            }
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
                height: 0px;
            }
        """)

        self.content_widget = QWidget()
        self.content_widget.setAttribute(Qt.WA_TranslucentBackground)
        self.content_widget.setStyleSheet("background: transparent;")
        self.content_layout = QVBoxLayout(self.content_widget)
        self.content_layout.setContentsMargins(16, 4, 16, 12)
        self.content_layout.setSpacing(8)
        self.content_layout.setAlignment(Qt.AlignTop | Qt.AlignHCenter)
        self.scroll.setWidget(self.content_widget)
        self.scroll.viewport().setStyleSheet("background: transparent;")
        c_layout.addWidget(self.scroll)

        root.addWidget(self.container)
        self.setLayout(root)

        self._switch_tab(self._current_tab)

    def _card_target_width(self) -> int:
        viewport_w = max(1, self.scroll.viewport().width())
        return max(280, min(380, viewport_w - 32))

    def _apply_center_widths(self):
        target_w = self._card_target_width()
        for w in self.content_widget.findChildren(QFrame):
            if w.objectName() == "card":
                w.setFixedWidth(target_w)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._apply_center_widths()

    def _apply_shadow(self):
        shadow = QGraphicsDropShadowEffect(self)
        shadow.setBlurRadius(24)
        shadow.setXOffset(0)
        shadow.setYOffset(8)
        shadow.setColor(QColor(0, 0, 0, 120))
        self.container.setGraphicsEffect(shadow)

    def _connect_monitor(self):
        self.monitor.new_text.connect(self._on_new_text)
        self.monitor.new_image.connect(self._on_new_image)

    def _on_new_text(self, text, item_type):
        self.storage.add_item(text, item_type)
        self._refresh_view()

    def _on_new_image(self, image: QImage):
        fname = f"{time.time_ns()}.png"
        path = self.storage.images_dir / fname
        image.save(str(path))
        self.storage.add_item(f"Image {image.width()}x{image.height()}", "image", str(path))
        self._refresh_view()

    def _switch_tab(self, index):
        self._current_tab = index
        for i, btn in enumerate(self.tabs):
            btn.setChecked(i == index)

        titles = ["Frequently used", "Emojis", "Snippets & Text", "Clipboard"]
        self.section_title.setText(titles[index])

        self.search_container.setVisible(index == 3)
        self.action_btn.setVisible(index in (2, 3))
        self.action_btn.setText("Clear all" if index == 3 else "")
        self.action_btn.setEnabled(index == 3)

        self._refresh_view()

    def _refresh_view(self):
        # Bump generation to cancel any pending incremental clipboard rendering.
        self._clipboard_build_gen += 1

        # Clear current content immediately
        while self.content_layout.count():
            child = self.content_layout.takeAt(0)
            if child is None:
                continue
            widget = child.widget()
            if widget:
                widget.setParent(None)
                widget.deleteLater()
            elif child.layout():
                # recursively clear sub-layouts
                def clear_layout(lo):
                    while lo.count():
                        c = lo.takeAt(0)
                        if c is None:
                            continue
                        w = c.widget()
                        if w:
                            w.setParent(None)
                            w.deleteLater()
                        elif c.layout():
                            clear_layout(c.layout())
                clear_layout(child.layout())

        if self._current_tab == 0:
            self._build_frequent_tab()
        elif self._current_tab == 1:
            self._build_emoji_tab()
        elif self._current_tab == 2:
            self._build_snippets_tab()
        else:
            self._build_clipboard_tab()

        self._apply_center_widths()
        self.content_widget.update()
        self.scroll.viewport().update()
        self.scroll.updateGeometry()

    def _build_frequent_tab(self):
        # Emojis section
        self.content_layout.addWidget(SectionHeader("Emojis"))
        emojis = self.storage.get_emojis()
        emoji_wrap = QWidget()
        grid = QGridLayout(emoji_wrap)
        grid.setContentsMargins(0, 0, 0, 0)
        grid.setHorizontalSpacing(8)
        grid.setVerticalSpacing(8)
        grid.setAlignment(Qt.AlignHCenter | Qt.AlignTop)

        # Responsive-ish column count based on current viewport width.
        viewport_w = max(1, self.scroll.viewport().width())
        cell = 52
        spacing = 8
        cols = max(1, (viewport_w + spacing) // (cell + spacing))
        cols = min(cols, 8)  # keep it visually compact

        for i, em in enumerate(emojis):
            btn = EmojiButton(em)
            btn.clicked.connect(lambda _, e=em: self._copy_text(e))
            grid.addWidget(btn, i // cols, i % cols)

        self.content_layout.addWidget(emoji_wrap)

        # Snippets section
        self.content_layout.addWidget(SectionHeader("Snippets & Text"))
        for s in self.storage.get_snippets()[:4]:
            card = self._make_snippet_card(s)
            self.content_layout.addWidget(card)

        # Recent history
        history = self.storage.get_history()
        if history:
            self.content_layout.addWidget(SectionHeader("Recent"))
            for item in history[:4]:
                card = ClipItemCard(item, self.storage)
                card.activated.connect(self._activate_item)
                card.pin_toggled.connect(self._toggle_pin)
                self.content_layout.addWidget(card)

        self.content_layout.addStretch()

    def _build_emoji_tab(self):
        all_emojis = self.storage.get_emojis()
        # Add more default emojis if list is short
        defaults = ["😂", "👍", "❤️", "🔥", "✨", "🙏", "😭", "🎉", "🤔", "👀",
                    "🚀", "💯", "⭐", "🎨", "💻", "☕", "🍕", "🐶", "🌈", "⚡",
                    "✅", "❌", "🔴", "🟢", "🔵", "⚪", "⚫", "🔒", "🔓", "📎",
                    "📧", "📱", "💡", "🔧", "📝", "📅", "⏰", "🌍", "🏠", "🏢"]
        for e in defaults:
            if e not in all_emojis:
                all_emojis.append(e)

        grid = QGridLayout()
        grid.setSpacing(8)
        cols = 5
        for i, em in enumerate(all_emojis):
            btn = EmojiButton(em)
            btn.clicked.connect(lambda _, e=em: self._copy_text(e))
            grid.addWidget(btn, i // cols, i % cols)
        self.content_layout.addLayout(grid)
        self.content_layout.addStretch()

    def _build_snippets_tab(self):
        for s in self.storage.get_snippets():
            card = self._make_snippet_card(s)
            self.content_layout.addWidget(card)
        self.content_layout.addStretch()

    def _make_snippet_card(self, snippet):
        card = QFrame()
        card.setObjectName("card")
        card.setStyleSheet("""
            QFrame#card {
                background-color: #2c2c2e;
                border: 1px solid #48484a;
                border-radius: 12px;
            }
            QFrame#card:hover {
                background-color: #3a3a3c;
                border: 1px solid #636366;
            }
        """)
        card.setCursor(QCursor(Qt.PointingHandCursor))
        layout = QVBoxLayout(card)
        layout.setContentsMargins(12, 12, 8, 12)
        layout.setSpacing(6)

        top = QHBoxLayout()
        top.setSpacing(6)
        s_type = snippet.get("type", "text")
        content = snippet.get("content", "")

        if s_type == "code":
            lbl = QLabel(f'<span style="color:#f4f4f5; font-family: monospace; font-size:13px;">{content}</span>')
            lbl.setTextFormat(Qt.RichText)
            lbl.setWordWrap(True)
            lbl.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        elif s_type == "url":
            lbl = QLabel(f'<span style="color:#0a84ff; font-size:13px;">{content}</span>')
            lbl.setTextFormat(Qt.RichText)
            lbl.setWordWrap(True)
            lbl.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        else:
            lbl = QLabel(content)
            lbl.setStyleSheet("color: #f4f4f5; font-size: 14px;")
            lbl.setWordWrap(True)
            lbl.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        top.addWidget(lbl, 1)

        pin = PinButton(pinned=snippet.get("pinned", False))
        # pin.toggled_pin.connect(...)
        top.addWidget(pin, alignment=Qt.AlignTop)
        layout.addLayout(top)

        def _on_click(event):
            self._copy_text(content)

        card.mousePressEvent = lambda e, c=content: (self._copy_text(c), None)[1]
        return card

    def _build_clipboard_tab(self):
        search = self.search_edit.text().strip()
        items = self.storage.get_history(search)
        if not items:
            empty = QLabel("No clipboard history yet" if not search else "No matches found")
            empty.setStyleSheet("color: #8e8e93; font-size: 14px; padding: 20px;")
            empty.setAlignment(Qt.AlignCenter)
            self.content_layout.addWidget(empty)
            self.content_layout.addStretch()
            return

        # Build in small batches so opening the window doesn't freeze the UI.
        gen = self._clipboard_build_gen
        batch_size = 28

        def add_batch(start_index: int):
            if gen != self._clipboard_build_gen:
                return
            end_index = min(len(items), start_index + batch_size)
            for item in items[start_index:end_index]:
                card = ClipItemCard(item, self.storage)
                card.activated.connect(self._activate_item)
                card.pin_toggled.connect(self._toggle_pin)
                self.content_layout.addWidget(card)

            if end_index >= len(items):
                self.content_layout.addStretch()
                return
            QTimer.singleShot(0, lambda: add_batch(end_index))

        add_batch(0)

    def _activate_item(self, item_id):
        items = self.storage._data["history"]
        for item in items:
            if item["id"] == item_id:
                if item.get("type") == "image" and item.get("image_path"):
                    img = QImage(item["image_path"])
                    if not img.isNull():
                        self.monitor.set_image(img)
                else:
                    self.monitor.set_text(item.get("content", ""))
                break
        # Flash feedback
        self.hide()
        QTimer.singleShot(50, self.show)
        QTimer.singleShot(100, self.hide)

    def _toggle_pin(self, item_id):
        self.storage.toggle_pin(item_id)
        self._refresh_view()

    def _clear_all(self):
        self.storage.clear_all()
        self._refresh_view()

    def _copy_text(self, text):
        self.monitor.set_text(text)
        self.hide()

    def eventFilter(self, watched, event):
        if not hasattr(self, "title_bar_widget"):
            return super().eventFilter(watched, event)

        if watched in (self.title_bar_widget, self.title_lbl):
            if event.type() == QEvent.MouseButtonPress and event.button() == Qt.LeftButton:
                # Don't start dragging when clicking the close button area.
                pos = event.position().toPoint()
                if watched is self.title_bar_widget and hasattr(self, "close_btn") and self.close_btn.geometry().contains(pos):
                    self._drag_active = False
                    return False
                # Prefer compositor-driven move on Wayland/modern WMs.
                if self.windowHandle() is not None and self.windowHandle().startSystemMove():
                    self._ignore_deactivate_until = time.monotonic() + 0.75
                    return True
                self._drag_active = True
                self._drag_offset = event.globalPosition().toPoint() - self.frameGeometry().topLeft()
                return True

            if event.type() == QEvent.MouseMove and self._drag_active and (event.buttons() & Qt.LeftButton):
                self.move(event.globalPosition().toPoint() - self._drag_offset)
                return True

            if event.type() == QEvent.MouseButtonRelease and event.button() == Qt.LeftButton:
                self._drag_active = False
                return True

        return super().eventFilter(watched, event)

    def _edge_at(self, pos: QPoint, margin: int = 10):
        x, y = pos.x(), pos.y()
        w, h = self.width(), self.height()
        left = x <= margin
        right = x >= w - margin
        top = y <= margin
        bottom = y >= h - margin

        edges = Qt.Edges()
        if left:
            edges |= Qt.LeftEdge
        if right:
            edges |= Qt.RightEdge
        if top:
            edges |= Qt.TopEdge
        if bottom:
            edges |= Qt.BottomEdge
        return edges if edges else None

    def _update_resize_cursor(self, edges):
        if not edges:
            self.unsetCursor()
            return
        # Diagonals
        if (edges & Qt.LeftEdge and edges & Qt.TopEdge) or (edges & Qt.RightEdge and edges & Qt.BottomEdge):
            self.setCursor(Qt.SizeFDiagCursor)
        elif (edges & Qt.RightEdge and edges & Qt.TopEdge) or (edges & Qt.LeftEdge and edges & Qt.BottomEdge):
            self.setCursor(Qt.SizeBDiagCursor)
        elif edges & (Qt.LeftEdge | Qt.RightEdge):
            self.setCursor(Qt.SizeHorCursor)
        else:
            self.setCursor(Qt.SizeVerCursor)

    def mouseMoveEvent(self, event):
        # Resize hover when not dragging content.
        if not (event.buttons() & Qt.LeftButton):
            local = event.position().toPoint()
            # Don't show resize cursor over the title bar (it feels weird there).
            if hasattr(self, "title_bar_widget") and self.title_bar_widget.geometry().contains(local):
                self._resize_edges = None
                self.unsetCursor()
            else:
                self._resize_edges = self._edge_at(local)
                self._update_resize_cursor(self._resize_edges)

        if event.buttons() == Qt.LeftButton and self.drag_pos is not None:
            self.move(event.globalPosition().toPoint() - self.drag_pos)
        super().mouseMoveEvent(event)

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            local_pos = event.position().toPoint()
            # Resize by grabbing window borders/corners.
            if self._resize_edges:
                if self.windowHandle() is not None and self.windowHandle().startSystemResize(self._resize_edges):
                    self._ignore_deactivate_until = time.monotonic() + 0.75
                    return
            # Header drag fallback (for X11) stays as-is.
            if hasattr(self, "title_bar_widget") and self.title_bar_widget.geometry().contains(local_pos):
                self.drag_pos = event.globalPosition().toPoint() - self.frameGeometry().topLeft()
            else:
                self.drag_pos = None
        super().mousePressEvent(event)

    def keyPressEvent(self, event):
        if event.key() == Qt.Key_Escape:
            self.hide()
        elif event.key() == Qt.Key_F and event.modifiers() == Qt.ControlModifier:
            if self.search_container.isVisible():
                self.search_edit.setFocus()
        super().keyPressEvent(event)

    def paintEvent(self, event):
        # Ensure rounded window shape
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        path = QPainterPath()
        path.addRoundedRect(self.rect(), 20, 20)
        painter.fillPath(path, QColor(28, 28, 30, 0))  # mostly transparent, container draws bg
        painter.end()
        super().paintEvent(event)

    def show_near_cursor(self):
        trace = os.environ.get("CLIPBOARD_MANAGER_TRACE", "").strip() not in ("", "0", "false", "False")
        t0 = time.perf_counter() if trace else 0.0
        pos = QCursor.pos()
        x = pos.x() - self.width() // 2
        y = pos.y() - self.height() // 2
        # Keep on screen
        screen = QApplication.primaryScreen().availableGeometry()
        if x < screen.left():
            x = screen.left() + 8
        if x + self.width() > screen.right():
            x = screen.right() - self.width() - 8
        if y < screen.top():
            y = screen.top() + 8
        if y + self.height() > screen.bottom():
            y = screen.bottom() - self.height() - 8
        self.move(x, y)
        self.show()
        self.raise_()
        self.activateWindow()
        self.search_edit.clear()

        # Defer heavy work to the next event-loop tick so the window can paint
        # immediately (prevents "loading" cursor / compositor spinner).
        def _deferred_open_refresh():
            # Ensure we capture the latest clipboard content when opening (important on Wayland).
            try:
                self.monitor.sync_now()
            except Exception:
                pass
            # Avoid doing a full rebuild twice (switch_tab already refreshes).
            if self._current_tab != 3:
                self._switch_tab(3)
            else:
                self._refresh_view()
            if trace:
                dt_ms = int((time.perf_counter() - t0) * 1000)
                print(f"[ClipboardManager] show_near_cursor (deferred) took {dt_ms}ms")

        QTimer.singleShot(0, _deferred_open_refresh)
