from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtGui import QColor, QCursor, QPainter, QPaintEvent, QPen
from PySide6.QtWidgets import QWidget


class CellCalibrator(QWidget):
    calibration_finished = Signal(int, int, int)
    calibration_cancelled = Signal()

    def __init__(self, initial_size: int = 30):
        super().__init__()
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint | Qt.WindowType.Tool)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_NoSystemBackground)
        
        self.cell_size = initial_size
        self.resize(self.cell_size, self.cell_size)

        self.timer = QTimer(self)
        self.timer.timeout.connect(self._follow_cursor)
        self.timer.start(10)  # ~100 fps

    def paintEvent(self, event: QPaintEvent) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.fillRect(self.rect(), QColor(0, 0, 0, 100))
        pen = QPen(QColor(255, 0, 0), 2)
        painter.setPen(pen)
        painter.drawRect(0, 0, self.width() - 1, self.height() - 1)
        painter.setPen(QColor(255, 255, 255))
        painter.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter, str(self.cell_size))

    def wheelEvent(self, event) -> None:
        delta = event.angleDelta().y()
        if delta > 0:
            self.cell_size += 2
        else:
            self.cell_size = max(10, self.cell_size - 2)
        self.resize(self.cell_size, self.cell_size)
        self.update()
        event.accept()

    def _follow_cursor(self) -> None:
        pos = QCursor.pos()
        self.move(pos.x() - self.cell_size // 2, pos.y() - self.cell_size // 2)

    def mousePressEvent(self, event) -> None:
        # Подтверждаем средней кнопкой мыши, чтобы левый клик не «проваливался»
        # в игру и не подхватывал предмет/орб.
        if event.button() == Qt.MouseButton.MiddleButton:
            self.timer.stop()
            self.calibration_finished.emit(self.x(), self.y(), self.cell_size)
            self.close()
            event.accept()
        # Правая кнопка отменяет калибровку без сохранения координат.
        elif event.button() == Qt.MouseButton.RightButton:
            self.timer.stop()
            self.calibration_cancelled.emit()
            self.close()
            event.accept()