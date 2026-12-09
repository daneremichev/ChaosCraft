import logging
import sys
from logging.handlers import RotatingFileHandler

from PySide6.QtWidgets import QApplication

from chaoscraft.config import get_log_path
from chaoscraft.ui.main_window import MainWindow
from chaoscraft.ui.theme import apply_dark_theme


def _configure_logging() -> None:
    handler = RotatingFileHandler(
        get_log_path(), encoding="utf-8", maxBytes=2_000_000, backupCount=3
    )
    handler.setFormatter(
        logging.Formatter("%(asctime)s %(levelname)s %(name)s: %(message)s")
    )
    logging.getLogger().addHandler(handler)
    logging.getLogger().setLevel(logging.INFO)


def main() -> None:
    _configure_logging()
    app = QApplication(sys.argv)
    apply_dark_theme(app)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
