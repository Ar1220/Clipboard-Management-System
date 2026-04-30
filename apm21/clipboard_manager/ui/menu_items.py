"""
Menu item widgets for more customized QMenu rows.

Qt doesn't support styling QAction rows directly (e.g. setStyleSheet on QAction),
so we use QWidgetAction with a lightweight clickable widget for destructive rows.
"""

from __future__ import annotations

from typing import Callable, Optional

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QHBoxLayout, QLabel, QMenu, QWidget, QWidgetAction


class ClickableMenuRow(QWidget):
    def __init__(
        self,
        *,
        menu: QMenu,
        text: str,
        left_icon: str = "",
        on_trigger: Callable[[], None],
        danger: bool = False,
        parent: Optional[QWidget] = None,
    ):
        super().__init__(parent)
        self._menu = menu
        self._on_trigger = on_trigger
        self._danger = danger

        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFixedHeight(38)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(14, 0, 14, 0)
        layout.setSpacing(10)

        self.icon_label = QLabel(left_icon)
        self.icon_label.setFixedWidth(18)
        self.icon_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.icon_label)

        self.text_label = QLabel(text)
        self.text_label.setAlignment(Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft)
        layout.addWidget(self.text_label, 1)

        self._apply_style(hovered=False)

    def _apply_style(self, *, hovered: bool):
        if self._danger:
            bg = "rgba(0,0,0,0)" if not hovered else "rgba(255, 82, 82, 0.18)"
            fg = "#ff6b6b" if not hovered else "#ffd6d6"
            border = "rgba(0,0,0,0)" if not hovered else "rgba(255, 82, 82, 0.25)"
        else:
            bg = "rgba(0,0,0,0)" if not hovered else "rgba(255,255,255,0.06)"
            fg = "#e0e0e0"
            border = "rgba(0,0,0,0)"

        self.setStyleSheet(
            f"""
            QWidget {{
                background-color: {bg};
                border: 1px solid {border};
                border-radius: 10px;
            }}
            QLabel {{
                color: {fg};
                font-size: 13px;
            }}
            """
        )

    def enterEvent(self, event):  # noqa: N802 (Qt API)
        self._apply_style(hovered=True)
        return super().enterEvent(event)

    def leaveEvent(self, event):  # noqa: N802 (Qt API)
        self._apply_style(hovered=False)
        return super().leaveEvent(event)

    def mousePressEvent(self, event):  # noqa: N802 (Qt API)
        if event.button() == Qt.MouseButton.LeftButton:
            self._menu.close()
            self._on_trigger()
            event.accept()
            return
        return super().mousePressEvent(event)


def add_destructive_row(menu: QMenu, *, text: str, left_icon: str, on_trigger: Callable[[], None]) -> QWidgetAction:
    action = QWidgetAction(menu)
    widget = ClickableMenuRow(menu=menu, text=text, left_icon=left_icon, on_trigger=on_trigger, danger=True)
    action.setDefaultWidget(widget)
    menu.addAction(action)
    return action

