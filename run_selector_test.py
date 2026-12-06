import sys
from PySide6.QtWidgets import QApplication
from chaoscraft.ui.region_selector import RegionSelector


def main():
    app = QApplication(sys.argv)
    selector = RegionSelector()
    selector.region_selected.connect(lambda coords: print(f"Selected region: {coords}"))
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
