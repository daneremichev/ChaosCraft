from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QPainter, QPaintEvent, QPen
from PySide6.QtWidgets import QWidget


class CellPreview(QWidget):
    """Прозрачный квадрат с зелёной рамкой для превью откалиброванной ячейки."""

    def __init__(self, x: int, y: int, size: int) -> None:
        super().__init__()
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Tool
            | Qt.WindowType.WindowTransparentForInput  # клики проходят сквозь
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setAttribute(Qt.WidgetAttribute.WA_NoSystemBackground)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        
        self.resize(size, size)
        self.move(x, y)

    def paintEvent(self, event: QPaintEvent) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.fillRect(self.rect(), QColor(76, 175, 80, 60))  # Полупрозрачный зелёный
        pen = QPen(QColor(76, 175, 80), 2)  # Зелёная рамка
        painter.setPen(pen)
        painter.drawRect(0, 0, self.width() - 1, self.height() - 1)
