"""
Preview Pane - Tabbed interface with Text View, Hex View, and Web View
"""
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, 
    QTextEdit, QStackedWidget, QPushButton, QFrame, QGraphicsDropShadowEffect
)
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QFont, QColor, QTextCharFormat, QSyntaxHighlighter, QKeySequence, QShortcut, QPixmap
from PySide6.QtCore import QByteArray
import base64
try:
    from PySide6.QtWebEngineWidgets import QWebEngineView
    WEBENGINE_AVAILABLE = True
except ImportError:
    WEBENGINE_AVAILABLE = False
    QWebEngineView = None

import re
from pygments import lex
from pygments.lexers import get_lexer_by_name, guess_lexer
from pygments.token import Token
from models import ClipboardEntry, ContentType
from styles import COLORS


class CodeHighlighter(QSyntaxHighlighter):
    """Syntax highlighter using Pygments"""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self._lexer = None
    
    def set_lexer(self, lexer):
        self._lexer = lexer
        self.rehighlight()
    
    def highlightBlock(self, text):
        if not self._lexer:
            return
        
        index = 0
        for token_type, value in lex(text, self._lexer):
            length = len(value)
            fmt = QTextCharFormat()
            
            # Map Pygments tokens to colors
            color = self._get_color(token_type)
            if color:
                fmt.setForeground(QColor(color))
            
            # Bold for keywords
            if token_type in Token.Keyword:
                fmt.setFontWeight(QFont.Weight.Bold)
            
            self.setFormat(index, length, fmt)
            index += length
    
    def _get_color(self, token_type) -> str:
        """Map token types to theme colors"""
        color_map = {
            Token.Keyword: '#c678dd',
            Token.Keyword.Namespace: '#c678dd',
            Token.Keyword.Declaration: '#c678dd',
            Token.Name.Function: '#61afef',
            Token.Name.Class: '#e5c07b',
            Token.Name.Namespace: '#e5c07b',
            Token.String: '#98c379',
            Token.String.Doc: '#7ec699',
            Token.Comment: '#5c6370',
            Token.Comment.Single: '#5c6370',
            Token.Comment.Multiline: '#5c6370',
            Token.Number: '#d19a66',
            Token.Number.Integer: '#d19a66',
            Token.Number.Float: '#d19a66',
            Token.Operator: '#56b6c2',
            Token.Punctuation: '#abb2bf',
            Token.Name.Builtin: '#e5c07b',
            Token.Name.Builtin.Pseudo: '#e5c07b',
            Token.Name.Decorator: '#61afef',
            Token.Name.Tag: '#e06c75',
            Token.Name.Attribute: '#d19a66',
        }
        
        for token_parent, color in color_map.items():
            if token_type in token_parent:
                return color
        
        return None


class CodeEditor(QWidget):
    """Text view with syntax highlighting and line numbers"""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("codeEditor")
        self._setup_ui()
    
    def _setup_ui(self):
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        
        # Line numbers
        self.line_numbers = QTextEdit()
        self.line_numbers.setObjectName("lineNumberArea")
        self.line_numbers.setFixedWidth(50)
        self.line_numbers.setReadOnly(True)
        self.line_numbers.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.line_numbers.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.line_numbers.setStyleSheet(f"""
            QTextEdit {{
                background-color: rgba(0,0,0,0.22);
                color: {COLORS['text_muted']};
                border: none;
                font-family: 'JetBrains Mono', 'Fira Code', 'Consolas', monospace;
                font-size: 13px;
                padding: 8px 8px;
            }}
        """)
        layout.addWidget(self.line_numbers)
        
        # Main editor
        self.editor = QTextEdit()
        self.editor.setObjectName("codeEditor")
        self.editor.setReadOnly(True)
        self.editor.setFont(QFont("JetBrains Mono", 13))
        self.editor.setStyleSheet(f"""
            QTextEdit {{
                background-color: transparent;
                color: {COLORS['text']};
                border: none;
                font-family: 'JetBrains Mono', 'Fira Code', 'Consolas', monospace;
                font-size: 13px;
                padding: 8px;
            }}
        """)
        
        # Syntax highlighter
        self.highlighter = CodeHighlighter(self.editor.document())
        
        # Sync scrolling
        self.editor.verticalScrollBar().valueChanged.connect(
            self.line_numbers.verticalScrollBar().setValue
        )
        
        layout.addWidget(self.editor, 1)
    
    def set_content(self, content: str, content_type: ContentType):
        """Set content with appropriate syntax highlighting"""
        self.editor.setPlainText(content)
        
        # Update line numbers
        lines = content.split('\n')
        line_nums = '\n'.join(str(i + 1) for i in range(len(lines)))
        self.line_numbers.setPlainText(line_nums)
        
        # Set syntax highlighter based on content type
        if content_type == ContentType.CODE:
            try:
                lexer = guess_lexer(content)
                self.highlighter.set_lexer(lexer)
            except:
                pass
        else:
            self.highlighter.set_lexer(None)


class HexView(QWidget):
    """Hex view for raw binary data inspection"""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("hexView")
        self._setup_ui()
    
    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(15, 15, 15, 15)
        
        self.text_edit = QTextEdit()
        self.text_edit.setReadOnly(True)
        self.text_edit.setFont(QFont("JetBrains Mono", 11))
        self.text_edit.setStyleSheet(f"""
            QTextEdit {{
                background-color: transparent;
                color: {COLORS['text']};
                border: none;
                font-family: 'JetBrains Mono', monospace;
                font-size: 12px;
            }}
        """)
        layout.addWidget(self.text_edit)
    
    def set_content(self, hex_data: str, content: str):
        """Display content in hex format"""
        if not hex_data:
            try:
                hex_data = content.encode('utf-8').hex()
            except:
                self.text_edit.setPlainText("Unable to generate hex view")
                return
        
        # Format hex data in standard format
        formatted = self._format_hex(hex_data, content)
        self.text_edit.setPlainText(formatted)
    
    def _format_hex(self, hex_data: str, original: str) -> str:
        """Format hex data with offset, hex, and ASCII columns"""
        try:
            data = bytes.fromhex(hex_data) if all(c in '0123456789abcdefABCDEF' for c in hex_data[:20]) else original.encode('utf-8')
        except:
            data = original.encode('utf-8', errors='replace')
        
        lines = []
        for i in range(0, len(data), 16):
            chunk = data[i:i+16]
            
            # Offset
            offset = f"{i:08x}"
            
            # Hex bytes
            hex_bytes = ' '.join(f"{b:02x}" for b in chunk)
            hex_bytes = hex_bytes.ljust(48)
            
            # ASCII representation
            ascii_repr = ''.join(chr(b) if 32 <= b < 127 else '.' for b in chunk)
            
            lines.append(f"{offset}  {hex_bytes}  |{ascii_repr}|")
        
        return '\n'.join(lines)


class WebPreview(QWidget):
    """Web view for HTML/link preview"""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("webPreview")
        self._setup_ui()
    
    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        
        if WEBENGINE_AVAILABLE and QWebEngineView:
            self.web_view = QWebEngineView()
            self.web_view.setObjectName("webView")
            self.web_view.setStyleSheet(f"""
                QWebEngineView {{
                    background-color: {COLORS['sidebar']};
                    border: 1px solid {COLORS['border']};
                    border-radius: 8px;
                }}
            """)
            layout.addWidget(self.web_view)
        else:
            self.web_view = None
            fallback = QLabel("Web preview requires PySide6-WebEngine\n\nInstall with: pip install PySide6-WebEngine")
            fallback.setAlignment(Qt.AlignmentFlag.AlignCenter)
            fallback.setStyleSheet(f"color: {COLORS['text_secondary']};")
            layout.addWidget(fallback)
    
    def set_content(self, html: str, url: str = ""):
        """Load HTML content or URL"""
        if not self.web_view:
            return
        if url and url.startswith('http'):
            self.web_view.setUrl(url)
        elif html:
            self.web_view.setHtml(html)
        else:
            empty_html = f"""
            <!DOCTYPE html>
            <html><head><style>
            body {{ background: {COLORS['sidebar']}; color: {COLORS['text_secondary']};
                    font-family: sans-serif; display: flex; align-items: center;
                    justify-content: center; height: 100vh; margin: 0; }}
            .empty {{ text-align: center; }}
            .icon {{ font-size: 64px; margin-bottom: 20px; opacity: 0.3; }}
            </style></head>
            <body><div class="empty">
                <div class="icon">&#128269;</div>
                <div>No web preview available</div>
            </div></body></html>
            """
            self.web_view.setHtml(empty_html)


class PreviewPane(QWidget):
    """Main preview pane with tabbed interface"""

    save_requested = Signal()
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("previewPane")
        self._current_entry = None
        self._image_original: QPixmap | None = None
        self._setup_ui()
    
    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        
        # Tab bar
        tab_bar = QFrame()
        tab_bar.setObjectName("tabBar")
        tab_bar.setStyleSheet(f"""
            QFrame#{tab_bar.objectName()} {{
                background-color: {COLORS['sidebar']};
                border-bottom: 1px solid {COLORS['border']};
            }}
            QPushButton#tabButton {{
                background-color: transparent;
                color: {COLORS['text_secondary']};
                border: none;
                border-radius: 12px;
                padding: 8px 16px;
                font-size: 13px;
                font-weight: 500;
            }}
            QPushButton#tabButton:hover {{
                color: {COLORS['text']};
                background-color: rgba(255, 255, 255, 0.05);
            }}
            QPushButton#tabButton[active="true"] {{
                color: {COLORS['text']};
                background-color: rgba(255, 255, 255, 0.08);
                border: 1px solid rgba(255, 255, 255, 0.08);
            }}
        """)
        tab_layout = QHBoxLayout(tab_bar)
        tab_layout.setContentsMargins(14, 10, 14, 10)
        tab_layout.setSpacing(10)
        
        self.tabs = []
        self.tab_names = ["Text View", "Hex View", "Image View"]
        if WEBENGINE_AVAILABLE:
            self.tab_names.append("Web View")
        
        for i, name in enumerate(self.tab_names):
            btn = QPushButton(name)
            btn.setObjectName("tabButton")
            btn.setCheckable(True)
            btn.setAutoExclusive(True)
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.setProperty("active", i == 0)
            
            btn.clicked.connect(lambda checked, idx=i: self._switch_tab(idx))
            tab_layout.addWidget(btn)
            self.tabs.append(btn)
        
        tab_layout.addStretch()

        # Save button (only visible while editing)
        self.save_btn = QPushButton("Save")
        self.save_btn.setObjectName("saveButtonSmall")
        self.save_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.save_btn.clicked.connect(self.save_requested.emit)
        self.save_btn.setVisible(False)
        tab_layout.addWidget(self.save_btn)

        layout.addWidget(tab_bar)
        
        # Card container for tab content (rounded, like the reference UI)
        self.preview_card = QFrame()
        self.preview_card.setObjectName("previewCard")
        self.preview_card.setStyleSheet(f"""
            QFrame#{self.preview_card.objectName()} {{
                background-color: rgba(255, 255, 255, 0.03);
                border: 1px solid {COLORS['border']};
                border-radius: 16px;
            }}
        """)
        shadow = QGraphicsDropShadowEffect(self.preview_card)
        shadow.setBlurRadius(24)
        shadow.setOffset(0, 8)
        shadow.setColor(QColor(0, 0, 0, 160))
        self.preview_card.setGraphicsEffect(shadow)
        card_layout = QVBoxLayout(self.preview_card)
        card_layout.setContentsMargins(16, 16, 16, 16)
        card_layout.setSpacing(0)

        # Stacked widget for tab content
        self.stack = QStackedWidget()
        
        # Text/Code view
        self.code_editor = CodeEditor()
        self.stack.addWidget(self.code_editor)
        
        # Hex view
        self.hex_view = HexView()
        self.stack.addWidget(self.hex_view)

        # Image view
        self.image_view = QLabel("No image")
        self.image_view.setObjectName("imageView")
        self.image_view.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.image_view.setScaledContents(False)
        self.image_view.setStyleSheet(
            f"color: {COLORS['text_secondary']}; font-size: 12px;"
        )
        self.stack.addWidget(self.image_view)
        
        # Web view (only if WebEngine available)
        if WEBENGINE_AVAILABLE:
            self.web_preview = WebPreview()
            self.stack.addWidget(self.web_preview)

        card_layout.addWidget(self.stack, 1)
        outer = QVBoxLayout()
        outer.setContentsMargins(18, 16, 18, 16)
        outer.setSpacing(0)
        outer.addWidget(self.preview_card, 1)
        layout.addLayout(outer, 1)
    
    def _switch_tab(self, index: int):
        """Switch to tab by index"""
        self.stack.setCurrentIndex(index)
        
        for i, btn in enumerate(self.tabs):
            btn.setProperty("active", i == index)
            btn.style().unpolish(btn)
            btn.style().polish(btn)
    
    def set_entry(self, entry: ClipboardEntry):
        """Display an entry in the preview pane"""
        self._current_entry = entry
        
        # Update code editor
        if entry.content_type == ContentType.IMAGE:
            self.code_editor.set_content("[Image clipboard item]", ContentType.TEXT)
        else:
            self.code_editor.set_content(entry.content, entry.content_type)
        
        # Update hex view
        if entry.content_type == ContentType.IMAGE:
            self.hex_view.set_content("", "Image content hidden")
        else:
            self.hex_view.set_content(entry.hex_data, entry.content)

        # Update image view
        self._set_image_content(entry.content)
        
        # Update web view (if available)
        if hasattr(self, 'web_preview') and self.web_preview:
            if entry.content_type == ContentType.LINK:
                self.web_preview.set_content(entry.html_preview, entry.content)
            else:
                self.web_preview.set_content(entry.html_preview, "")

        # Auto-switch tab for images
        if entry.content_type == ContentType.IMAGE:
            self._switch_tab(self.tab_names.index("Image View"))
        else:
            self._switch_tab(0)

    def _set_image_content(self, content: str):
        if not content or not content.startswith("data:image/"):
            self.image_view.setText("No image")
            self.image_view.setPixmap(QPixmap())
            self._image_original = None
            return
        try:
            header, b64 = content.split(",", 1)
            raw = base64.b64decode(b64)
            pix = QPixmap()
            pix.loadFromData(raw)
            if pix.isNull():
                raise ValueError("invalid image data")
            self._image_original = pix
            scaled = self._scale_image_pixmap(pix)
            self.image_view.setText("")
            self.image_view.setPixmap(scaled)
        except Exception:
            self.image_view.setPixmap(QPixmap())
            self.image_view.setText("Unable to render image")
            self._image_original = None

    def _scale_image_pixmap(self, pix: QPixmap) -> QPixmap:
        # Account for the label's padding and avoid scaling to 0x0 on first paint.
        target = self.image_view.size()
        if target.width() < 10 or target.height() < 10:
            target.setWidth(1000)
            target.setHeight(700)
        return pix.scaled(target, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)

    def resizeEvent(self, event):  # noqa: N802 (Qt API)
        if self._image_original and not self._image_original.isNull():
            self.image_view.setPixmap(self._scale_image_pixmap(self._image_original))
        return super().resizeEvent(event)
    
    def get_current_entry(self) -> ClipboardEntry:
        return self._current_entry
    
    def enable_editing(self, enabled: bool):
        """Toggle editing mode for the code editor"""
        self.code_editor.editor.setReadOnly(not enabled)
        self.save_btn.setVisible(enabled)
        if enabled:
            self.code_editor.editor.setStyleSheet(f"""
                QTextEdit {{
                    background-color: #252525;
                    color: {COLORS['text']};
                    border: 1px solid {COLORS['accent']};
                    font-family: 'JetBrains Mono', monospace;
                    font-size: 13px;
                    padding: 15px;
                }}
            """)
        else:
            self.code_editor.editor.setStyleSheet(f"""
                QTextEdit {{
                    background-color: {COLORS['sidebar']};
                    color: {COLORS['text']};
                    border: none;
                    font-family: 'JetBrains Mono', monospace;
                    font-size: 13px;
                    padding: 15px;
                }}
            """)
    
    def get_edited_content(self) -> str:
        """Get current content from the editor"""
        return self.code_editor.editor.toPlainText()
