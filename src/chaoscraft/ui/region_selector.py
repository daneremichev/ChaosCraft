from PySide6.QtCore import QPoint, Qt, Signal
from PySide6.QtGui import QColor, QMouseEvent, QPainter, QPaintEvent, QPen
from PySide6.QtWidgets import QWidget


class RegionSelector(QWidget):
    region_selected = Signal(tuple)

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self._start_point: QPoint | None = None
        self._current_point: QPoint | None = None
        self._is_selecting = False

        # Window setup
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.showFullScreen()

    def mousePressEvent(self, event: QMouseEvent) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self._start_point = event.position().toPoint()
            self._current_point = self._start_point
            self._is_selecting = True

    def mouseMoveEvent(self, event: QMouseEvent) -> None:
        if self._is_selecting and self._start_point:
            self._current_point = event.position().toPoint()
            self.update()

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        if event.button() == Qt.MouseButton.LeftButton and self._start_point and self._current_point:
            x1, y1 = self._start_point.x(), self._start_point.y()
            x2, y2 = self._current_point.x(), self._current_point.y()

            x = min(x1, x2)
            y = min(y1, y2)
            width = abs(x1 - x2)
            height = abs(y1 - y2)

            if width > 5 and height > 5:
                self.region_selected.emit((x, y, width, height))

            self._is_selecting = False
            self.close()

    def paintEvent(self, event: QPaintEvent) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        # Draw semi-transparent background
        painter.fillRect(self.rect(), QColor(0, 0, 0, 100))

        # Draw selection rectangle
        if self._is_selecting and self._start_point and self._current_point:
            x = min(self._start_point.x(), self._current_point.x())
            y = min(self._start_point.y(), self._current_point.y())
            width = abs(self._start_point.x() - self._current_point.x())
            height = abs(self._start_point.y() - self._current_point.y())

            pen = QPen(QColor(255, 0, 0), 2)
            painter.setPen(pen)
            painter.drawRect(x, y, width, height)
