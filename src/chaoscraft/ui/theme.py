"""Тёмная тема (#161616 поле, #242424 элементы, #080808 окантовка/панель) + шрифт Roboto."""

from PySide6.QtGui import QColor, QFont, QFontDatabase, QPalette
from PySide6.QtWidgets import QApplication

from chaoscraft.config import get_resource_path

_FONT_FILES = ("fonts/Roboto-Regular.ttf", "fonts/Roboto-Bold.ttf")

DARK_STYLESHEET = """
QWidget {
    background-color: #161616;
    color: #e0e0e0;
}
QMainWindow {
    background-color: transparent;
}
QDialog {
    background-color: #161616;
}
#mainContainer {
    background-color: #080808;
    border: 4px solid #080808;
    border-radius: 12px;
}
QLabel {
    background-color: transparent;
}
QPushButton, QComboBox, QLineEdit, QSpinBox {
    background-color: #242424;
    color: #e0e0e0;
    border: 1px solid #2e2e2e;
    border-radius: 4px;
}
QTextEdit {
    background-color: #161616;
    color: #e0e0e0;
    border: 1px solid #2e2e2e;
    border-radius: 4px;
}
QComboBox, QLineEdit, QSpinBox {
    min-height: 22px;
    max-height: 22px;
}
QPushButton {
    border: none;
    min-height: 24px;
    max-height: 24px;
    padding: 0 8px;
}
QPushButton:hover {
    background-color: #2e2e2e;
    border-color: #3a3a3a;
}
QPushButton:pressed {
    background-color: #1e1e1e;
}
QPushButton:disabled {
    color: #6a6a6a;
    background-color: #1c1c1c;
}
QPushButton#btnUpdateDB {
    border: 1px solid #2e2e2e;
    min-height: 22px;
    max-height: 22px;
}
QToolButton {
    background-color: transparent;
    border: none;
    border-radius: 4px;
}
QToolButton:hover {
    background-color: #2e2e2e;
}
QLineEdit, QSpinBox, QComboBox {
    padding: 0 6px;
}
QComboBox::drop-down {
    border: none;
    width: 20px;
}
QComboBox::down-arrow {
    image: url(__ARROW_DOWN__);
    width: 10px;
    height: 10px;
}
QComboBox QAbstractItemView {
    background-color: #242424;
    color: #e0e0e0;
    border: 1px solid #2e2e2e;
    selection-background-color: #2f3b4a;
    selection-color: #ffffff;
}
QSpinBox::up-button, QSpinBox::down-button {
    background-color: #2e2e2e;
    border: none;
    width: 16px;
}
QSpinBox::up-arrow {
    image: url(__ARROW_UP__);
    width: 8px;
    height: 8px;
}
QSpinBox::down-arrow {
    image: url(__ARROW_DOWN__);
    width: 8px;
    height: 8px;
}
QTextEdit {
    padding: 4px;
}
QToolTip {
    background-color: #242424;
    color: #e0e0e0;
    border: 1px solid #2e2e2e;
}
QScrollBar:vertical {
    background: #161616;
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
    background: #161616;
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
#titleBar {
    background-color: transparent;
    border: none;
}
#titleBar QLabel {
    background-color: transparent;
    color: #ffffff;
}
#contentArea {
    background-color: transparent;
    border: none;
}
"""


def _dark_palette() -> QPalette:
    """Тёмная палитра для примитивов стиля (флажки, выделение и т.п.)."""
    palette = QPalette()
    palette.setColor(QPalette.ColorRole.Window, QColor("#161616"))
    palette.setColor(QPalette.ColorRole.WindowText, QColor("#e0e0e0"))
    palette.setColor(QPalette.ColorRole.Base, QColor("#242424"))
    palette.setColor(QPalette.ColorRole.AlternateBase, QColor("#2e2e2e"))
    palette.setColor(QPalette.ColorRole.Text, QColor("#e0e0e0"))
    palette.setColor(QPalette.ColorRole.Button, QColor("#242424"))
    palette.setColor(QPalette.ColorRole.ButtonText, QColor("#e0e0e0"))
    palette.setColor(QPalette.ColorRole.BrightText, QColor("#ffffff"))
    palette.setColor(QPalette.ColorRole.Highlight, QColor("#2f3b4a"))
    palette.setColor(QPalette.ColorRole.HighlightedText, QColor("#ffffff"))
    palette.setColor(QPalette.ColorRole.ToolTipBase, QColor("#242424"))
    palette.setColor(QPalette.ColorRole.ToolTipText, QColor("#e0e0e0"))
    return palette


def _asset_path(resource: str) -> str:
    return str(get_resource_path("chaoscraft.assets", resource)).replace("\\", "/")


def apply_dark_theme(app: QApplication) -> None:
    for font_file in _FONT_FILES:
        path = get_resource_path("chaoscraft.assets", font_file)
        if path.exists():
            QFontDatabase.addApplicationFont(str(path))
    app.setFont(QFont("Roboto", 9))
    app.setPalette(_dark_palette())
    stylesheet = (
        DARK_STYLESHEET
        .replace("__ARROW_DOWN__", _asset_path("arrow-down.svg"))
        .replace("__ARROW_UP__", _asset_path("arrow-up.svg"))
    )
    app.setStyleSheet(stylesheet)
