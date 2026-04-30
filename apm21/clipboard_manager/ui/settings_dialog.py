"""
Settings Dialog - Configuration for retention, theme, hotkeys
"""
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, 
    QSpinBox, QLineEdit, QCheckBox, QPushButton,
    QGroupBox, QFormLayout, QMessageBox, QKeySequenceEdit
)
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QFont, QKeySequence

from styles import COLORS


class SettingsDialog(QDialog):
    """Settings dialog for clipboard manager configuration"""
    
    settings_saved = Signal(dict)
    
    def __init__(self, current_settings: dict = None, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Settings")
        self.setMinimumWidth(450)
        self.setStyleSheet(f"""
            QDialog {{
                background-color: {COLORS['sidebar']};
                color: {COLORS['text']};
            }}
            QLabel {{
                color: {COLORS['text']};
            }}
            QGroupBox {{
                color: {COLORS['text']};
                border: 1px solid {COLORS['border']};
                border-radius: 8px;
                margin-top: 12px;
                padding-top: 10px;
                font-weight: 600;
            }}
            QGroupBox::title {{
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 5px;
            }}
        """)
        
        self.settings = current_settings or self._default_settings()
        self._setup_ui()
    
    def _default_settings(self) -> dict:
        return {
            'retention_days': 60,
            'show_on_startup': True,
            'minimize_to_tray': True,
            'global_hotkey': 'Alt+V',
            'auto_detect_code': True,
            'max_history': 1000,
        }
    
    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setSpacing(15)
        layout.setContentsMargins(20, 20, 20, 20)
        
        # Title
        title = QLabel("Settings")
        title.setFont(QFont("Inter", 18, QFont.Weight.Bold))
        layout.addWidget(title)
        
        # --- Data Retention Group ---
        retention_group = QGroupBox("Data Retention")
        retention_layout = QFormLayout(retention_group)
        
        self.retention_spin = QSpinBox()
        self.retention_spin.setRange(1, 365)
        self.retention_spin.setValue(self.settings.get('retention_days', 60))
        self.retention_spin.setSuffix(" days")
        self.retention_spin.setStyleSheet(f"""
            QSpinBox {{
                background-color: {COLORS['input_bg']};
                border: 1px solid {COLORS['border_hover']};
                border-radius: 6px;
                padding: 8px;
                color: {COLORS['text']};
            }}
        """)
        retention_layout.addRow("Delete entries older than:", self.retention_spin)
        
        self.max_history_spin = QSpinBox()
        self.max_history_spin.setRange(100, 10000)
        self.max_history_spin.setValue(self.settings.get('max_history', 1000))
        self.max_history_spin.setSingleStep(100)
        self.max_history_spin.setStyleSheet(f"""
            QSpinBox {{
                background-color: {COLORS['input_bg']};
                border: 1px solid {COLORS['border_hover']};
                border-radius: 6px;
                padding: 8px;
                color: {COLORS['text']};
            }}
        """)
        retention_layout.addRow("Maximum history size:", self.max_history_spin)
        
        layout.addWidget(retention_group)
        
        # --- Behavior Group ---
        behavior_group = QGroupBox("Behavior")
        behavior_layout = QVBoxLayout(behavior_group)
        
        self.startup_check = QCheckBox("Show on system startup")
        self.startup_check.setChecked(self.settings.get('show_on_startup', True))
        behavior_layout.addWidget(self.startup_check)
        
        self.tray_check = QCheckBox("Minimize to system tray")
        self.tray_check.setChecked(self.settings.get('minimize_to_tray', True))
        behavior_layout.addWidget(self.tray_check)
        
        self.code_check = QCheckBox("Auto-detect code snippets")
        self.code_check.setChecked(self.settings.get('auto_detect_code', True))
        behavior_layout.addWidget(self.code_check)
        
        layout.addWidget(behavior_group)
        
        # --- Hotkeys Group ---
        hotkey_group = QGroupBox("Global Hotkeys")
        hotkey_layout = QFormLayout(hotkey_group)
        
        self.hotkey_edit = QLineEdit()
        self.hotkey_edit.setText(self.settings.get('global_hotkey', 'Alt+V'))
        self.hotkey_edit.setPlaceholderText("e.g., Alt+V")
        self.hotkey_edit.setStyleSheet(f"""
            QLineEdit {{
                background-color: {COLORS['input_bg']};
                border: 1px solid {COLORS['border_hover']};
                border-radius: 6px;
                padding: 8px 12px;
                color: {COLORS['text']};
            }}
            QLineEdit:focus {{
                border: 1px solid {COLORS['accent']};
            }}
        """)
        hotkey_layout.addRow("Show window:", self.hotkey_edit)
        
        layout.addWidget(hotkey_group)
        
        layout.addStretch()
        
        # --- Buttons ---
        buttons_layout = QHBoxLayout()
        buttons_layout.addStretch()
        
        self.cancel_btn = QPushButton("Cancel")
        self.cancel_btn.setStyleSheet(f"""
            QPushButton {{
                background-color: {COLORS['input_bg']};
                color: {COLORS['text']};
                border: 1px solid {COLORS['border_hover']};
                border-radius: 6px;
                padding: 8px 16px;
            }}
            QPushButton:hover {{
                background-color: {COLORS['border_hover']};
            }}
        """)
        self.cancel_btn.clicked.connect(self.reject)
        buttons_layout.addWidget(self.cancel_btn)
        
        self.save_btn = QPushButton("Save")
        self.save_btn.setObjectName("primaryButton")
        self.save_btn.setStyleSheet(f"""
            QPushButton {{
                background-color: {COLORS['accent']};
                color: #ffffff;
                border: none;
                border-radius: 6px;
                padding: 8px 24px;
                font-weight: 500;
            }}
            QPushButton:hover {{
                background-color: {COLORS['accent_hover']};
            }}
        """)
        self.save_btn.clicked.connect(self._save_settings)
        buttons_layout.addWidget(self.save_btn)
        
        layout.addLayout(buttons_layout)
    
    def _save_settings(self):
        """Save and emit settings"""
        new_settings = {
            'retention_days': self.retention_spin.value(),
            'max_history': self.max_history_spin.value(),
            'show_on_startup': self.startup_check.isChecked(),
            'minimize_to_tray': self.tray_check.isChecked(),
            'auto_detect_code': self.code_check.isChecked(),
            'global_hotkey': self.hotkey_edit.text(),
        }
        
        self.settings_saved.emit(new_settings)
        self.accept()
    
    def get_settings(self) -> dict:
        return self.settings


class ConfirmDialog(QDialog):
    """Confirmation dialog for destructive actions"""
    
    def __init__(self, title: str, message: str, parent=None):
        super().__init__(parent)
        self.setWindowTitle(title)
        self.setMinimumWidth(350)
        self.setStyleSheet(f"""
            QDialog {{
                background-color: {COLORS['sidebar']};
                color: {COLORS['text']};
            }}
        """)
        
        layout = QVBoxLayout(self)
        layout.setSpacing(15)
        layout.setContentsMargins(20, 20, 20, 20)
        
        msg_label = QLabel(message)
        msg_label.setWordWrap(True)
        msg_label.setStyleSheet(f"color: {COLORS['text']}; font-size: 14px;")
        layout.addWidget(msg_label)
        
        buttons = QHBoxLayout()
        buttons.addStretch()
        
        cancel_btn = QPushButton("Cancel")
        cancel_btn.setStyleSheet(f"""
            QPushButton {{
                background-color: {COLORS['input_bg']};
                color: {COLORS['text']};
                border: 1px solid {COLORS['border_hover']};
                border-radius: 6px;
                padding: 8px 16px;
            }}
            QPushButton:hover {{
                background-color: {COLORS['border_hover']};
            }}
        """)
        cancel_btn.clicked.connect(self.reject)
        buttons.addWidget(cancel_btn)
        
        confirm_btn = QPushButton("Delete")
        confirm_btn.setStyleSheet(f"""
            QPushButton {{
                background-color: {COLORS['danger']};
                color: #ffffff;
                border: none;
                border-radius: 6px;
                padding: 8px 24px;
                font-weight: 500;
            }}
            QPushButton:hover {{
                background-color: #ff6b6b;
            }}
        """)
        confirm_btn.clicked.connect(self.accept)
        buttons.addWidget(confirm_btn)
        
        layout.addLayout(buttons)
