#!/usr/bin/env python3
"""
Clipboard Manager - Real-Time Clipboard Monitor and Manager
A modern, dark-themed clipboard history application for Linux.

Features:
- Real-time clipboard monitoring
- SQLite persistence
- Syntax highlighting for code
- Tabbed preview (Text, Hex, Web)
- Search and filtering
- Pinned/favorite items
- Metadata tracking
- Global hotkeys
- Auto-cleanup of old entries

Dependencies: PySide6, pyperclip, pygments, pynput
"""

import sys
import os

# Add the application directory to Python path
app_dir = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, app_dir)

# Set Qt platform plugin path if needed (for some Linux distros)
if 'QT_QPA_PLATFORM_PLUGIN_PATH' not in os.environ:
    import PySide6
    qt_dir = os.path.dirname(PySide6.__file__)
    plugin_path = os.path.join(qt_dir, 'Qt', 'plugins')
    if os.path.exists(plugin_path):
        os.environ['QT_QPA_PLATFORM_PLUGIN_PATH'] = plugin_path

from PySide6.QtWidgets import QApplication
from PySide6.QtCore import Qt
from PySide6.QtGui import QFont, QFontDatabase

from ui.main_window import ClipboardManagerWindow
from styles import get_stylesheet


def main():
    """Application entry point"""
    # Enable high DPI scaling
    if hasattr(Qt, 'AA_EnableHighDpiScaling'):
        QApplication.setAttribute(Qt.ApplicationAttribute.AA_EnableHighDpiScaling, True)
    if hasattr(Qt, 'AA_UseHighDpiPixmaps'):
        QApplication.setAttribute(Qt.ApplicationAttribute.AA_UseHighDpiPixmaps, True)
    
    # Create application
    app = QApplication(sys.argv)
    app.setApplicationName("Clipboard Manager")
    app.setApplicationVersion("1.0.0")
    app.setOrganizationName("clipboard-manager")
    
    # Set application font
    font = QFont("Inter", 10)
    if not QFontDatabase.hasFamily("Inter"):
        font = QFont("Noto Sans", 10)
    if not QFontDatabase.hasFamily("Noto Sans"):
        font = QFont("DejaVu Sans", 10)
    app.setFont(font)
    
    # Apply global stylesheet
    app.setStyleSheet(get_stylesheet())
    
    # Create and show main window
    window = ClipboardManagerWindow()
    window.show()
    
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
