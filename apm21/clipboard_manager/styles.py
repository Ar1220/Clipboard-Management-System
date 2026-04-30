"""
Dark Theme QSS Styles for Clipboard Manager
Inspired by the reference screenshots (soft borders, rounded cards, subtle contrast).
"""

def get_stylesheet() -> str:
    return """
    /* ===== MAIN WINDOW ===== */
    QMainWindow {
        background-color: #000000;
        color: #e0e0e0;
        border: none;
    }
    
    QWidget {
        background-color: #0b0c0f;
        color: #e0e0e0;
        font-family: 'Inter', 'Segoe UI', 'Helvetica Neue', sans-serif;
        font-size: 13px;
    }

    QStackedWidget {
        background-color: transparent;
    }

    QFrame {
        background-color: transparent;
    }

    #appFrame {
        background-color: #0b0c0f;
        border: 1px solid rgba(255, 255, 255, 0.06);
        border-radius: 18px;
    }
    
    /* ===== SIDEBAR ===== */
    #sidebar {
        background-color: #0e1015;
        border-right: 1px solid rgba(255, 255, 255, 0.06);
        min-width: 320px;
        max-width: 380px;
    }
    
    /* ===== SEARCH BAR ===== */
    #searchContainer {
        background-color: transparent;
    }

    #searchPill {
        background-color: rgba(255, 255, 255, 0.04);
        border: 1px solid rgba(255, 255, 255, 0.06);
        border-radius: 16px;
    }

    #searchPill:focus-within {
        border: 1px solid rgba(74, 158, 255, 0.9);
    }

    #searchIcon {
        color: #7c8798;
        font-size: 13px;
    }

    #searchInput {
        background-color: transparent;
        border: none;
        color: #e0e0e0;
        font-size: 14px;
    }

    #searchInput::placeholder {
        color: #666b75;
    }
    
    /* ===== SCROLL AREAS ===== */
    QScrollArea {
        border: none;
        background-color: transparent;
    }
    
    QScrollBar:vertical {
        background-color: transparent;
        width: 6px;
        border-radius: 3px;
    }
    
    QScrollBar::handle:vertical {
        background-color: rgba(255, 255, 255, 0.18);
        border-radius: 3px;
        min-height: 30px;
    }
    
    QScrollBar::handle:vertical:hover {
        background-color: rgba(255, 255, 255, 0.26);
    }
    
    QScrollBar::add-line:vertical,
    QScrollBar::sub-line:vertical {
        height: 0px;
    }
    
    QScrollBar::add-page:vertical,
    QScrollBar::sub-page:vertical {
        background-color: transparent;
    }
    
    QScrollBar:horizontal {
        background-color: transparent;
        height: 6px;
        border-radius: 3px;
    }
    
    QScrollBar::handle:horizontal {
        background-color: rgba(255, 255, 255, 0.18);
        border-radius: 3px;
        min-width: 30px;
    }
    
    /* ===== CLIPBOARD ITEM CARDS ===== */
    #clipItem {
        background-color: rgba(255, 255, 255, 0.04);
        border-radius: 14px;
        margin: 4px 10px;
        padding: 12px;
        border: 1px solid rgba(255, 255, 255, 0.06);
    }
    
    #clipItem:hover {
        background-color: rgba(255, 255, 255, 0.06);
        border: 1px solid rgba(255, 255, 255, 0.09);
    }
    
    #clipItem[selected="true"] {
        background-color: rgba(74, 158, 255, 0.10);
        border: 1px solid rgba(74, 158, 255, 0.85);
    }
    
    #clipItem[selected="true"] #itemTitle {
        color: #4a9eff;
    }
    
    #itemTitle {
        color: #e0e0e0;
        font-size: 13px;
        font-weight: 600;
    }
    
    #itemSnippet {
        color: #888888;
        font-size: 12px;
    }
    
    #itemMeta {
        color: #555555;
        font-size: 11px;
    }
    
    #copyCountBadge {
        background-color: rgba(255, 255, 255, 0.06);
        color: #888888;
        border-radius: 8px;
        padding: 2px 8px;
        font-size: 11px;
    }
    
    #typeIcon {
        color: #4a9eff;
        font-size: 14px;
        font-family: monospace;
    }
    
    /* ===== PIN / STAR ICONS ===== */
    #pinIcon, #starIcon {
        font-size: 14px;
    }

    /* ===== ITEM MORE (⋯) BUTTON ===== */
    #moreButton {
        color: #7c8798;
        background-color: transparent;
        border: 1px solid transparent;
        border-radius: 10px;
        padding: 2px 8px;
        font-size: 16px;
    }

    #moreButton:hover {
        color: #c6cbd6;
        background-color: rgba(255, 255, 255, 0.06);
        border: 1px solid rgba(255, 255, 255, 0.06);
    }
    
    /* ===== SIDEBAR FOOTER ===== */
    #sidebarFooter {
        background-color: #0e1015;
        border-top: 1px solid rgba(255, 255, 255, 0.06);
        padding: 10px;
    }

    /* ===== METADATA BAR ===== */
    #metadataBar {
        background-color: #0e1015;
        border-top: 1px solid rgba(255, 255, 255, 0.06);
    }
    
    #shortcutLabel {
        color: #555555;
        font-size: 11px;
    }
    
    /* ===== ACTIONS BUTTON ===== */
    #actionsButton {
        background-color: rgba(255, 255, 255, 0.04);
        color: #e0e0e0;
        border: 1px solid rgba(255, 255, 255, 0.07);
        border-radius: 16px;
        padding: 8px 16px;
        font-size: 13px;
        font-weight: 500;
    }
    
    #actionsButton:hover {
        background-color: rgba(255, 255, 255, 0.06);
    }
    
    #actionsButton::menu-indicator {
        image: none;
    }

    /* ===== SMALL SAVE BUTTON (EDITOR) ===== */
    #saveButtonSmall {
        background-color: rgba(255, 255, 255, 0.05);
        color: #e0e0e0;
        border: 1px solid rgba(255, 255, 255, 0.08);
        border-radius: 12px;
        padding: 6px 12px;
        font-size: 12px;
        font-weight: 600;
    }

    #saveButtonSmall:hover {
        background-color: rgba(255, 255, 255, 0.07);
        border: 1px solid rgba(255, 255, 255, 0.10);
    }

    #saveButtonSmall:pressed {
        background-color: rgba(255, 255, 255, 0.09);
    }
    
    /* ===== PREVIEW PANE ===== */
    #previewPane {
        background-color: #0b0c0f;
    }
    
    /* ===== TABS ===== */
    #tabBar {
        background-color: #0f1115;
        border-bottom: 1px solid rgba(255, 255, 255, 0.06);
    }

    /* ===== MENUS (GLOBAL) ===== */
    QMenu {
        background-color: #141821;
        border: 1px solid rgba(255, 255, 255, 0.08);
        border-radius: 14px;
        padding: 8px;
    }

    QMenu::item {
        color: #e0e0e0;
        padding: 10px 14px;
        border-radius: 10px;
    }

    QMenu::item:selected {
        background-color: rgba(255, 255, 255, 0.06);
    }

    QMenu::separator {
        height: 1px;
        background-color: rgba(255, 255, 255, 0.06);
        margin: 6px 10px;
    }
    
    #tabButton {
        background-color: transparent;
        color: #7c8798;
        border: 1px solid transparent;
        border-radius: 14px;
        padding: 8px 16px;
        font-size: 13px;
        font-weight: 600;
    }
    
    #tabButton:hover {
        color: #c6cbd6;
        background-color: rgba(255, 255, 255, 0.05);
    }
    
    #tabButton[active="true"] {
        color: #e0e0e0;
        background-color: rgba(255, 255, 255, 0.07);
        border: 1px solid rgba(255, 255, 255, 0.08);
    }
    
    /* ===== CODE EDITOR ===== */
    #codeEditor {
        background-color: transparent;
        color: #e0e0e0;
        border: none;
        font-family: 'JetBrains Mono', 'Fira Code', 'Consolas', monospace;
        font-size: 13px;
        padding: 8px;
        line-height: 1.6;
    }

    QTextEdit {
        background-color: transparent;
        color: #e0e0e0;
        border: none;
    }
    
    #codeEditor QScrollBar:vertical {
        width: 8px;
    }
    
    /* ===== LINE NUMBER AREA ===== */
    #lineNumberArea {
        background-color: rgba(0,0,0,0.22);
        color: #444444;
        font-family: 'JetBrains Mono', 'Fira Code', 'Consolas', monospace;
        font-size: 13px;
        padding: 8px 8px;
        text-align: right;
    }
    
    /* ===== HEX VIEW ===== */
    #hexView {
        background-color: transparent;
        color: #e0e0e0;
        border: none;
        font-family: 'JetBrains Mono', monospace;
        font-size: 12px;
        padding: 15px;
    }

    /* ===== IMAGE VIEW ===== */
    #imageView {
        background-color: transparent;
        border: none;
    }
    
    /* ===== WEB VIEW ===== */
    #webView {
        background-color: transparent;
        border: none;
    }
    
    /* ===== METADATA BAR ===== */
    #metadataBar {
        background-color: #0e1015;
        border-top: 1px solid rgba(255, 255, 255, 0.06);
    }
    
    /* ===== DIALOGS ===== */
    QDialog {
        background-color: #1a1a1a;
        color: #e0e0e0;
    }
    
    QLineEdit {
        background-color: #252525;
        border: 1px solid #333333;
        border-radius: 6px;
        padding: 8px 12px;
        color: #e0e0e0;
    }
    
    QLineEdit:focus {
        border: 1px solid #4a9eff;
    }
    
    QSpinBox {
        background-color: #252525;
        border: 1px solid #333333;
        border-radius: 6px;
        padding: 8px;
        color: #e0e0e0;
    }
    
    QCheckBox {
        color: #e0e0e0;
        spacing: 8px;
    }
    
    QCheckBox::indicator {
        width: 18px;
        height: 18px;
        border-radius: 4px;
        border: 1px solid #444444;
        background-color: #252525;
    }
    
    QCheckBox::indicator:checked {
        background-color: #4a9eff;
        border: 1px solid #4a9eff;
    }
    
    QLabel {
        color: #e0e0e0;
    }
    
    /* ===== PUSH BUTTONS ===== */
    QPushButton {
        background-color: #252525;
        color: #e0e0e0;
        border: 1px solid #333333;
        border-radius: 6px;
        padding: 8px 16px;
        font-size: 13px;
    }
    
    QPushButton:hover {
        background-color: #333333;
    }
    
    QPushButton:pressed {
        background-color: #444444;
    }
    
    QPushButton#primaryButton {
        background-color: #4a9eff;
        color: #ffffff;
        border: none;
    }
    
    QPushButton#primaryButton:hover {
        background-color: #5aabff;
    }
    
    QPushButton#dangerButton {
        background-color: #ff5252;
        color: #ffffff;
        border: none;
    }
    
    QPushButton#dangerButton:hover {
        background-color: #ff6b6b;
    }
    
    /* ===== COMBO BOX ===== */
    QComboBox {
        background-color: #252525;
        border: 1px solid #333333;
        border-radius: 6px;
        padding: 8px 12px;
        color: #e0e0e0;
    }
    
    QComboBox::drop-down {
        border: none;
        width: 20px;
    }
    
    QComboBox QAbstractItemView {
        background-color: #252525;
        border: 1px solid #333333;
        color: #e0e0e0;
        selection-background-color: #333333;
    }
    
    /* ===== TOOLTIP ===== */
    QToolTip {
        background-color: #252525;
        color: #e0e0e0;
        border: 1px solid #333333;
        border-radius: 6px;
        padding: 6px 10px;
    }
    
    /* ===== STATUS BAR HINT ===== */
    #statusHint {
        color: #444444;
        font-size: 11px;
    }
    """


# Color palette reference
COLORS = {
    'background': '#0b0c0f',
    'sidebar': '#0f1115',
    'card': 'rgba(255,255,255,0.04)',
    'card_hover': 'rgba(255,255,255,0.06)',
    'border': '#1f232c',
    'border_hover': '#262b34',
    'text': '#e0e0e0',
    'text_secondary': '#888888',
    'text_muted': '#555555',
    'accent': '#4a9eff',
    'accent_hover': '#5aabff',
    'danger': '#ff5252',
    'input_bg': '#141821',
    'success': '#4caf50',
    'warning': '#ff9800',
}
