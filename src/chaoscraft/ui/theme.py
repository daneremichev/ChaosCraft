"""Тёмная тема (#191919 фон, #202020 элементы) + шрифт Roboto."""

from PySide6.QtGui import QFont, QFontDatabase
from PySide6.QtWidgets import QApplication

from chaoscraft.config import get_resource_path

_FONT_FILES = ("fonts/Roboto-Regular.ttf", "fonts/Roboto-Bold.ttf")

DARK_STYLESHEET = """
QWidget {
    background-color: #191919;
    color: #e0e0e0;
}
QMainWindow, QDialog {
    background-color: #191919;
}
QLabel {
    background-color: transparent;
}
QPushButton, QComboBox, QLineEdit, QSpinBox, QTextEdit {
    background-color: #202020;
    color: #e0e0e0;
    border: 1px solid #2e2e2e;
    border-radius: 4px;
}
QPushButton {
    padding: 5px 12px;
}
QPushButton:hover {
    background-color: #2a2a2a;
    border-color: #3a3a3a;
}
QPushButton:pressed {
    background-color: #242424;
}
QPushButton:disabled {
    color: #6a6a6a;
    background-color: #1c1c1c;
}
QToolButton {
    background-color: transparent;
    border: none;
    border-radius: 4px;
}
QToolButton:hover {
    background-color: #2a2a2a;
}
QLineEdit, QSpinBox, QComboBox {
    padding: 4px 8px;
}
QComboBox::drop-down {
    border: none;
    width: 22px;
}
QComboBox QAbstractItemView {
    background-color: #202020;
    color: #e0e0e0;
    border: 1px solid #2e2e2e;
    selection-background-color: #2f3b4a;
    selection-color: #ffffff;
}
QSpinBox::up-button, QSpinBox::down-button {
    background-color: #2a2a2a;
    border: none;
    width: 18px;
}
QTextEdit {
    padding: 4px;
}
QToolTip {
    background-color: #202020;
    color: #e0e0e0;
    border: 1px solid #2e2e2e;
}
QScrollBar:vertical {
    background: #191919;
    width: 10px;
}
QScrollBar::handle:vertical {
    background: #2e2e2e;
    border-radius: 5px;
    min-height: 20px;
}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
    height: 0;
}
QScrollBar:horizontal {
    background: #191919;
    height: 10px;
}
QScrollBar::handle:horizontal {
    background: #2e2e2e;
    border-radius: 5px;
    min-width: 20px;
}
QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {
    width: 0;
}
"""


def apply_dark_theme(app: QApplication) -> None:
    for font_file in _FONT_FILES:
        path = get_resource_path("chaoscraft.assets", font_file)
        if path.exists():
            QFontDatabase.addApplicationFont(str(path))
    app.setFont(QFont("Roboto", 10))
    app.setStyleSheet(DARK_STYLESHEET)
