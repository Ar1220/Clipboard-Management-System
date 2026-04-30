"""
Metadata Bar - Shows detailed info about the selected clipboard entry
"""
from PySide6.QtWidgets import (
    QWidget, QGridLayout, QHBoxLayout, QLabel
)
from PySide6.QtCore import Qt
from PySide6.QtGui import QFont

from models import ClipboardEntry, ContentType
from styles import COLORS


class MetadataBar(QWidget):
    """Bottom metadata panel showing entry details"""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("metadataBar")
        self._setup_ui()
    
    def _setup_ui(self):
        self.layout = QGridLayout(self)
        self.layout.setContentsMargins(20, 12, 20, 12)
        self.layout.setHorizontalSpacing(30)
        self.layout.setVerticalSpacing(10)
        
        # Row 0: Application | Type
        self.app_label = self._create_meta_label("Application")
        self.layout.addWidget(self.app_label, 0, 0)
        
        self.app_value = self._create_meta_value(">_  Unknown")
        self.layout.addWidget(self.app_value, 0, 1)
        
        self.type_label = self._create_meta_label("Type")
        self.layout.addWidget(self.type_label, 0, 2)
        
        self.type_value = self._create_meta_value("Text")
        self.layout.addWidget(self.type_value, 0, 3)
        
        # Row 1: Char Count | URL Source
        self.char_label = self._create_meta_label("Char Count")
        self.layout.addWidget(self.char_label, 1, 0)
        
        self.char_value = self._create_meta_value("0")
        self.layout.addWidget(self.char_value, 1, 1)
        
        self.url_label = self._create_meta_label("URL Source")
        self.layout.addWidget(self.url_label, 1, 2)
        
        self.url_value = self._create_meta_value("--")
        self.url_value.setStyleSheet(f"color: {COLORS['text_secondary']};")
        self.layout.addWidget(self.url_value, 1, 3)
        
        # Row 2: Copy Count | Tags
        self.copy_label = self._create_meta_label("Copy Count")
        self.layout.addWidget(self.copy_label, 2, 0)
        
        self.copy_value = self._create_meta_value("0")
        self.layout.addWidget(self.copy_value, 2, 1)
        
        self.tags_label = self._create_meta_label("Tags/Labels")
        self.layout.addWidget(self.tags_label, 2, 2)
        
        self.tags_container = QWidget()
        self.tags_layout = QHBoxLayout(self.tags_container)
        self.tags_layout.setContentsMargins(0, 0, 0, 0)
        self.tags_layout.setSpacing(6)
        self.tags_layout.addStretch()
        self.layout.addWidget(self.tags_container, 2, 3)
        
        # Row 3: Created | Modified
        self.created_label = self._create_meta_label("Created")
        self.layout.addWidget(self.created_label, 3, 0)
        
        self.created_value = self._create_meta_value("--")
        self.layout.addWidget(self.created_value, 3, 1)
        
        self.modified_label = self._create_meta_label("Modified")
        self.layout.addWidget(self.modified_label, 3, 2)
        
        self.modified_value = self._create_meta_value("--")
        self.layout.addWidget(self.modified_value, 3, 3)
        
        # Make columns stretch properly
        self.layout.setColumnStretch(1, 1)
        self.layout.setColumnStretch(3, 1)
    
    def _create_meta_label(self, text: str) -> QLabel:
        """Create a metadata label (the key)"""
        label = QLabel(text)
        label.setStyleSheet(f"""
            color: {COLORS['text_muted']};
            font-size: 12px;
        """)
        return label
    
    def _create_meta_value(self, text: str) -> QLabel:
        """Create a metadata value (the data)"""
        label = QLabel(text)
        label.setStyleSheet(f"""
            color: {COLORS['text']};
            font-size: 12px;
            font-weight: 500;
        """)
        return label
    
    def _create_tag_badge(self, text: str) -> QLabel:
        """Create a tag badge"""
        label = QLabel(text)
        label.setStyleSheet(f"""
            QLabel {{
                background-color: {COLORS['input_bg']};
                color: {COLORS['text_secondary']};
                border: 1px solid {COLORS['border_hover']};
                border-radius: 12px;
                padding: 4px 12px;
                font-size: 11px;
            }}
        """)
        return label
    
    def set_entry(self, entry: ClipboardEntry):
        """Update metadata display with entry data"""
        if not entry:
            return
        
        self.app_value.setText(f">_  {entry.source_app}")
        self.type_value.setText(entry.content_type.value)
        self.char_value.setText(str(entry.char_count))
        self.copy_value.setText(str(entry.copy_count))
        
        # URL Source
        if entry.url_source:
            self.url_value.setText(entry.url_source)
            self.url_value.setStyleSheet(f"color: {COLORS['accent']};")
        else:
            self.url_value.setText("--")
            self.url_value.setStyleSheet(f"color: {COLORS['text_secondary']};")
        
        # Tags
        # Clear existing tags
        while self.tags_layout.count() > 1:  # keep stretch
            item = self.tags_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        
        for tag in entry.tags:
            badge = self._create_tag_badge(tag)
            self.tags_layout.insertWidget(self.tags_layout.count() - 1, badge)
        
        # Timestamps
        from datetime import datetime
        
        if isinstance(entry.created_at, str):
            created_dt = datetime.fromisoformat(entry.created_at)
        else:
            created_dt = entry.created_at
        
        if isinstance(entry.modified_at, str):
            modified_dt = datetime.fromisoformat(entry.modified_at)
        else:
            modified_dt = entry.modified_at
        
        self.created_value.setText(created_dt.strftime("%b %d, %I:%M %p"))
        self.modified_value.setText(modified_dt.strftime("%b %d, %I:%M %p"))
    
    def clear(self):
        """Clear all metadata"""
        self.app_value.setText(">_  Unknown")
        self.type_value.setText("Text")
        self.char_value.setText("0")
        self.copy_value.setText("0")
        self.url_value.setText("--")
        self.url_value.setStyleSheet(f"color: {COLORS['text_secondary']};")
        
        while self.tags_layout.count() > 1:
            item = self.tags_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        
        self.created_value.setText("--")
        self.modified_value.setText("--")
