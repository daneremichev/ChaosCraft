import json
import logging
import os
import re
import sys
import threading
import time
from typing import Any

from PySide6.QtCore import QEvent, QSize, Qt, Signal
from PySide6.QtGui import QColor, QFont, QIcon, QPainter, QPainterPath, QPen, QTransform
from PySide6.QtWidgets import (
    QApplication,
    QComboBox,
    QCompleter,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QSizePolicy,
    QSpinBox,
    QTextEdit,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from chaoscraft.config import (
    DEFAULT_GAME_PROCESS_NAME,
    DEFAULT_STOP_HOTKEY,
    Config,
    get_resource_path,
)
from chaoscraft.data.loader import load_affixes
from chaoscraft.data.updater import update_affixes
from chaoscraft.domain.item_parser import item_class_to_tag, parse_item_text
from chaoscraft.domain.models import CraftResult, StopReason, is_defence_compatible
from chaoscraft.io.clipboard_reader import ClipboardReader
from chaoscraft.io.input_controller import InputController
from chaoscraft.io.window_focus import focus_game_window
from chaoscraft.services.crafting_service import CraftingService
from chaoscraft.services.sound_service import SoundService
from chaoscraft.ui.cell_calibrator import CellCalibrator
from chaoscraft.ui.cell_preview import CellPreview
from chaoscraft.ui.log_handler import QtLogHandler
from chaoscraft.ui.theme import apply_dark_theme

logger = logging.getLogger(__name__)


class _RoundedFrame(QFrame):
    """QFrame, который сам рисует скруглённый фон с опциональной рамкой."""

    def __init__(self, color: str, radius: int = 8, border_color: str | None = None, parent=None) -> None:
        super().__init__(parent)
        self._color = QColor(color)
        self._radius = float(radius)
        self._border = QColor(border_color) if border_color else None

    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        r = self._radius
        path = QPainterPath()
        path.addRoundedRect(0.5, 0.5, float(self.width()) - 1.0, float(self.height()) - 1.0, r, r)
        if self._border is not None:
            painter.setPen(QPen(self._border, 1))
        else:
            painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(self._color)
        painter.drawPath(path)
        painter.end()


class _TitleBar(QFrame):
    """Кастомный тайтлбар: заголовок, кнопки и перетаскивание окна."""

    def __init__(self, window: QMainWindow, title: str, close_icon: QIcon, min_icon: QIcon) -> None:
        super().__init__(window)
        self._window = window
        self._drag_offset = None

        self.setObjectName("titleBar")

        layout = QHBoxLayout(self)
        layout.setContentsMargins(16, 5, 10, 5)
        layout.setSpacing(4)

        self.lbl_title = QLabel(title)
        self.lbl_title.setFont(QFont("Roboto", 10, QFont.Weight.Bold))
        layout.addWidget(self.lbl_title)
        layout.addStretch()

        self.btn_min = QToolButton()
        self.btn_min.setIcon(min_icon)
        self.btn_min.setIconSize(QSize(16, 16))
        self.btn_min.setFixedSize(26, 24)
        self.btn_min.setAutoRaise(True)
        self.btn_min.setToolTip("Minimize")
        self.btn_min.clicked.connect(window.showMinimized)

        self.btn_close = QToolButton()
        self.btn_close.setIcon(close_icon)
        self.btn_close.setIconSize(QSize(16, 16))
        self.btn_close.setFixedSize(26, 24)
        self.btn_close.setAutoRaise(True)
        self.btn_close.setToolTip("Close")
        self.btn_close.clicked.connect(window.close)

        layout.addWidget(self.btn_min)
        layout.addWidget(self.btn_close)

    def mousePressEvent(self, event) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self._drag_offset = event.globalPosition().toPoint() - self._window.frameGeometry().topLeft()
            event.accept()

    def mouseMoveEvent(self, event) -> None:
        if self._drag_offset is not None and event.buttons() & Qt.MouseButton.LeftButton:
            self._window.move(event.globalPosition().toPoint() - self._drag_offset)
            event.accept()

    def mouseReleaseEvent(self, event) -> None:
        self._drag_offset = None
        event.accept()

    def paintEvent(self, event) -> None:
        """Рисует фон тайтлбара со скруглёнными верхними углами."""
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        r = 8.0
        w = float(self.width())
        h = float(self.height())
        path = QPainterPath()
        path.moveTo(0.0, r)
        path.arcTo(0.0, 0.0, 2 * r, 2 * r, 180.0, -90.0)
        path.lineTo(w - r, 0.0)
        path.arcTo(w - 2 * r, 0.0, 2 * r, 2 * r, 90.0, -90.0)
        path.lineTo(w, h)
        path.lineTo(0.0, h)
        path.closeSubpath()
        painter.fillPath(path, QColor("#080808"))
        painter.end()


class MainWindow(QMainWindow):
    WINDOW_TITLE = "Chaos Craft"

    service_finished = Signal(object)
    item_detected = Signal()
    update_finished = Signal()
    update_progress = Signal(str)
    stop_requested = Signal()

    def __init__(self) -> None:
        super().__init__()
        # Окно программы всегда поверх игры, даже без фокуса.
        self.setWindowFlag(Qt.WindowType.WindowStaysOnTopHint, True)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setWindowFlag(Qt.WindowType.FramelessWindowHint, True)
        self.setWindowTitle(self.WINDOW_TITLE)

        icon_path = get_resource_path("chaoscraft.assets", "icon.png")
        if icon_path.exists():
            self.setWindowIcon(QIcon(str(icon_path)))

        # State
        self.stash_cell_info: tuple[int, int, int] | None = None
        self.item_cell_info: tuple[int, int, int] | None = None
        self.item_level: int | None = None
        self.item_defence: frozenset[str] = frozenset()
        self.service: CraftingService | None = None
        self.sound_service = SoundService()
        self._update_error: Exception | None = None
        self._update_result: Any | None = None
        self._detect_error: Any = None
        self._detect_result: Any = None
        self.selected_affix: str | None = None
        self.current_targets: list[str] = []
        self.affix_profiles: dict[str, list[str]] = {}
        self.last_base_tag: str | None = None
        self.preview_widget = None
        self._stop_hotkey_handle: Any = None
        
        # UI Setup
        central_widget = QWidget()
        central_widget.setObjectName("mainContainer")
        self.setCentralWidget(central_widget)
        main_layout = QVBoxLayout(central_widget)
        main_layout.setContentsMargins(4, 4, 4, 4)
        self.grid_layout = QGridLayout()
        self.grid_layout.setContentsMargins(14, 6, 14, 6)
        self.grid_layout.setVerticalSpacing(8)
        self.grid_layout.setHorizontalSpacing(8)

        _min_icon = QIcon(str(get_resource_path("chaoscraft.assets", "minus.svg")))
        _close_icon = QIcon(str(get_resource_path("chaoscraft.assets", "x.svg")))
        self.title_bar = _TitleBar(self, self.WINDOW_TITLE, _close_icon, _min_icon)
        self.lbl_title = self.title_bar.lbl_title
        main_layout.addWidget(self.title_bar)

        self.btn_help = QToolButton()
        self.btn_help.setIcon(QIcon(str(get_resource_path("chaoscraft.assets", "lightbulb.svg"))))
        self.btn_help.setIconSize(QSize(16, 16))
        self.btn_help.setFixedSize(24, 24)
        self.btn_help.setAutoRaise(True)
        self.btn_help.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_help.setToolTip(
            "ChaosCraft — automated chaos crafting for Path of Exile 2.\n\n"
            "Workflow:\n"
            "1. Calibrate the cells: Orb (currency) and Item.\n"
            "   Mouse wheel resizes the cell; middle click confirms; right-click cancels.\n"
            "2. Pick a Base Type and a Target Affix (the '+' button adds a target).\n"
            "3. Set the Orbs Limit.\n"
            "4. Click Start and switch to the game (starts after 3 sec).\n"
            f"5. Stop — the {DEFAULT_STOP_HOTKEY.upper()} key (works even while crafting).\n\n"
            "Behavior:\n"
            "• The window stays on top of the game. During item auto-detect and crafting,\n"
            "  mouse clicks and hover pass through the window to the game.\n"
            "• Shift is held automatically — don't touch it while crafting.\n"
            "• Failsafe: if the game loses focus, Shift is released and setup restarts."
        )

        self.grid_layout.addWidget(self.btn_help, 0, 3, Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)

        # Calibration Row (Row 0)
        calibration_label = QLabel("Calibration:")
        self.btn_calib_orb = QPushButton("Orb")
        self.btn_calib_orb.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.btn_calib_orb.setToolTip("Calibrate currency cell.")
        
        self.btn_calib_item = QPushButton("Item")
        self.btn_calib_item.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.btn_calib_item.setToolTip("Calibrate item cell.")

        calib_layout = QHBoxLayout()
        calib_layout.addWidget(self.btn_calib_orb, 1)
        calib_layout.addWidget(self.btn_calib_item, 1)
        
        self.btn_calib_orb.installEventFilter(self)
        self.btn_calib_item.installEventFilter(self)

        self.grid_layout.addWidget(calibration_label, 0, 0)
        self.grid_layout.addLayout(calib_layout, 0, 1)

        # Base Type Input (Row 1)
        base_label = QLabel("Base Type:")
        self.cb_base_type = QComboBox()
        self.cb_base_type.setMinimumWidth(200)
        self.cb_base_type.setStyleSheet("""
            QComboBox QAbstractItemView::item:disabled {
                background-color: #333333;
                min-height: 2px;
                color: transparent;
            }
        """)
        # Weapons
        for text, data in [
            ("Wands", "wand"), ("Sceptres", "sceptre"), ("Bows", "bow"),
            ("Crossbows", "crossbow"), ("Staves", "staff"),
            ("Axes", "axe"), ("Swords", "sword"), ("Maces", "mace"),
            ("Daggers", "dagger"), ("Claws", "claw"), ("Spears", "spear"),
            ("Flails", "flail"), ("Quarterstaves", "warstaff"),
        ]:
            self.cb_base_type.addItem(text, data)
        self.cb_base_type.insertSeparator(self.cb_base_type.count())
        # Armor
        for text, data in [
            ("Gloves", "gloves"), ("Body Armours", "body_armour"),
            ("Helmets", "helmet"), ("Boots", "boots"), ("Shields", "shield"),
        ]:
            self.cb_base_type.addItem(text, data)
        self.cb_base_type.insertSeparator(self.cb_base_type.count())
        # Off-hand
        for text, data in [
            ("Quivers", "quiver"), ("Focuses", "focus"), ("Traps", "trap"),
        ]:
            self.cb_base_type.addItem(text, data)
        self.cb_base_type.insertSeparator(self.cb_base_type.count())
        # Jewelry
        for text, data in [
            ("Rings", "ring"), ("Amulets", "amulet"), ("Belts", "belt"),
            ("Talismans", "talisman"),
        ]:
            self.cb_base_type.addItem(text, data)
        self.cb_base_type.insertSeparator(self.cb_base_type.count())
        # Waystones
        self.cb_base_type.addItem("Waystones", "waystone")
        
        self.cb_base_type.setMinimumWidth(150)
        self.cb_base_type.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)

        self.grid_layout.addWidget(base_label, 1, 0)
        self.grid_layout.addWidget(self.cb_base_type, 1, 1)

        # Target Affix Input (Row 2)
        affix_label = QLabel("Target Affix:")
        self.cb_affix = QComboBox()
        self.cb_affix.setEditable(True)
        self.cb_affix.setInsertPolicy(QComboBox.InsertPolicy.NoInsert)
        self.cb_affix.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
        self.cb_affix.setMinimumContentsLength(20)
        self.cb_affix.setMinimumWidth(200)
        self.cb_affix.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.cb_affix.view().setMinimumWidth(400)

        completer = QCompleter(self.cb_affix.model(), self)
        completer.setCompletionMode(QCompleter.CompletionMode.PopupCompletion)
        completer.setFilterMode(Qt.MatchFlag.MatchContains)
        completer.setCaseSensitivity(Qt.CaseSensitivity.CaseInsensitive)
        self.cb_affix.setCompleter(completer)

        line_edit = self.cb_affix.lineEdit()
        if line_edit:
            line_edit.textChanged.connect(self._on_affix_text_changed)

        self.cb_base_type.currentIndexChanged.connect(self._on_base_type_changed)
        self.cb_base_type.currentIndexChanged.connect(self.reload_affix_combobox)
        self.reload_affix_combobox()
        self.cb_affix.activated.connect(self._on_affix_selected)
        
        self.btn_add_affix = QPushButton()
        self.btn_add_affix.setIcon(QIcon(str(get_resource_path("chaoscraft.assets", "plus.svg"))))
        self.btn_add_affix.setIconSize(QSize(16, 16))
        self.btn_add_affix.setFixedSize(24, 24)
        self.btn_add_affix.setStyleSheet("QPushButton { border: none; font-weight: bold; }")
        self.grid_layout.addWidget(self.btn_add_affix, 2, 3, Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        
        self.grid_layout.addWidget(affix_label, 2, 0)
        self.grid_layout.addWidget(self.cb_affix, 2, 1)

        # Max Currency Input + Update DB (merged Row 3)
        currency_label = QLabel("Orbs Limit:")
        self.spin_max_currency = QSpinBox()
        self.spin_max_currency.setMinimumWidth(90)
        self.spin_max_currency.setToolTip("Maximum amount of orbs to spend.")
        self.spin_max_currency.setRange(1, 9999)
        self.spin_max_currency.setValue(100)
        self.spin_max_currency.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Fixed)

        self.btn_update_affixes = QPushButton("Update DB")
        self.btn_update_affixes.setObjectName("btnUpdateDB")
        self.btn_update_affixes.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)

        self.grid_layout.addWidget(currency_label, 3, 0)
        limits_layout = QHBoxLayout()
        limits_layout.addStretch(1)
        limits_layout.addWidget(self.spin_max_currency)
        limits_layout.addWidget(self.btn_update_affixes)
        limits_layout.addStretch(1)
        self.grid_layout.addLayout(limits_layout, 3, 1)

        # Control Buttons, Status & Log Toggle (Row 5)
        self.lbl_status = QLabel("Ready")
        
        self.btn_start = QPushButton("Start")
        self.btn_start.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.btn_start.setToolTip("Start crafting. Make sure the game window is active.")
        
        self.btn_stop = QPushButton("Stop")
        self.btn_stop.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.btn_stop.setToolTip(f"Emergency stop (or {DEFAULT_STOP_HOTKEY.upper()}).")
        self.btn_stop.setEnabled(False)
        
        control_layout = QHBoxLayout()
        control_layout.addWidget(self.btn_start)
        control_layout.addWidget(self.btn_stop)
        
        # Log Panel Setup
        self.log_text = QTextEdit()
        self.log_text.setReadOnly(True)
        self.log_text.setMinimumHeight(150)
        self.log_text.setVisible(False)
        
        self.btn_toggle_logs = QToolButton()
        _chevron_path = str(get_resource_path("chaoscraft.assets", "chevron-down.svg"))
        self._icon_chevron_down = QIcon(_chevron_path)
        self._icon_chevron_up = QIcon(
            self._icon_chevron_down.pixmap(QSize(16, 16)).transformed(QTransform().rotate(180))
        )
        self.btn_toggle_logs.setIcon(self._icon_chevron_down)
        self.btn_toggle_logs.setIconSize(QSize(16, 16))
        self.btn_toggle_logs.setAutoRaise(True)
        self.btn_toggle_logs.setFixedSize(24, 24)
        self.btn_toggle_logs.setCursor(Qt.CursorShape.PointingHandCursor)
        
        # Размещаем все элементы на одной строке (Row 5)
        self.grid_layout.addWidget(self.lbl_status, 5, 0)
        self.grid_layout.addLayout(control_layout, 5, 1)
        self.grid_layout.addWidget(self.btn_toggle_logs, 5, 3, Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)

        # Connections
        self.btn_calib_orb.clicked.connect(lambda: self._open_selector("stash"))
        self.btn_calib_item.clicked.connect(lambda: self._open_selector("item"))
        self.btn_start.clicked.connect(self._on_start)
        self.btn_stop.clicked.connect(self._on_stop)
        self.btn_update_affixes.clicked.connect(self._on_update_affixes_clicked)
        self.service_finished.connect(self._on_service_finished)
        self.item_detected.connect(self._on_item_detect_finished)
        self.update_finished.connect(self._on_update_finished)
        self.update_progress.connect(self.lbl_status.setText)
        self.btn_toggle_logs.clicked.connect(self._toggle_logs)
        self.btn_add_affix.clicked.connect(self._on_add_affix_clicked)
        self.stop_requested.connect(self._on_stop)
        
        self.grid_layout.setColumnStretch(1, 1)
        content_area = _RoundedFrame("#161616", 8, "#202020")
        content_area.setObjectName("contentArea")
        content_layout = QVBoxLayout(content_area)
        content_layout.setContentsMargins(0, 0, 0, 0)
        content_layout.setSpacing(0)
        content_layout.addLayout(self.grid_layout)
        content_layout.addStretch()
        content_layout.addWidget(self.log_text)
        main_layout.addWidget(content_area)

        # Logger Setup
        self.log_handler = QtLogHandler()
        self.log_handler.log_emitted.connect(self.log_text.append)
        logging.getLogger().addHandler(self.log_handler)
        logging.getLogger().setLevel(logging.INFO)
        self._load_settings()
        self.setFixedWidth(self.minimumSizeHint().width())
        
    def reload_affix_combobox(self) -> None:
        self.cb_affix.clear()

        base_type_tag = self.cb_base_type.currentData()
        if base_type_tag is None:
            return

        tablet_tags = {"waystone", "map", "area"}

        try:
            all_affixes = load_affixes()
            filtered_affixes = [a for a in all_affixes if base_type_tag in a.get("item_classes", [])]

            item_level = self.item_level
            if item_level:
                filtered_affixes = [
                    a for a in filtered_affixes
                    if a.get("required_level", 0) <= item_level
                ]

            # Фильтр по типу защиты (str/int/dex) для брони
            filtered_affixes = [
                a for a in filtered_affixes
                if is_defence_compatible(self.item_defence, a.get("defence_tags", []))
            ]

            if base_type_tag in tablet_tags:
                for affix in filtered_affixes:
                    self.cb_affix.addItem(affix["text"])
                    self.cb_affix.setItemData(self.cb_affix.count() - 1, affix["text"])
                return

            # --- Логика для основных предметов ---
            from collections import OrderedDict

            # 1. Группируем, сохраняя порядок появления групп в исходном списке
            groups = OrderedDict()
            for affix in filtered_affixes:
                base_id = re.sub(r'\d+_?$', '', affix["id"])
                if base_id not in groups:
                    groups[base_id] = []
                groups[base_id].append(affix)

            # Total prefix/suffix tiers (each tier is a separate entry) for the
            # drop-chance estimate. RePoE spawn weights are uniform (all 1), so a
            # specific tier is ~1 / total_tiers_of_its_type per affix roll.
            total_prefix = sum(1 for a in filtered_affixes if a["type"] == "prefix")
            total_suffix = sum(1 for a in filtered_affixes if a["type"] == "suffix")

            # Split groups by type so prefixes and suffixes render in their own section.
            prefix_groups = [
                (bid, affixes) for bid, affixes in groups.items()
                if affixes[0]["type"] == "prefix"
            ]
            suffix_groups = [
                (bid, affixes) for bid, affixes in groups.items()
                if affixes[0]["type"] == "suffix"
            ]

            self._add_affix_section("— Prefixes —", prefix_groups, total_prefix)
            self._add_affix_section("— Suffixes —", suffix_groups, total_suffix)

        except (FileNotFoundError, ValueError) as e:
            logger.error(f"Error loading affixes: {e}")
            QMessageBox.critical(self, "Update error", f"Не удалось загрузить список аффиксов:\n{e!s}")
            
    def _add_affix_section(self, title: str, groups: list, total_tiers: int) -> None:
        if not groups:
            return
        self._add_affix_header(title)

        def get_num(a):
            m = re.search(r'(\d+)_?$', a["id"])
            return int(m.group(1)) if m else 0

        is_first = True
        for base_id, affixes in groups:
            # Sort each mod's tiers descending so the best tier is first.
            affixes.sort(key=get_num, reverse=True)
            total = len(affixes)

            if not is_first:
                self.cb_affix.insertSeparator(self.cb_affix.count())
            is_first = False

            for i, affix in enumerate(affixes):
                display_text = affix["text"]
                if total > 1:
                    display_text += f" (T{i + 1})"

                idx = self.cb_affix.count()
                self.cb_affix.addItem(display_text)
                self.cb_affix.setItemData(idx, affix["text"])

                if total_tiers:
                    chance = 100.0 / total_tiers
                    tooltip = (
                        f"{affix['text']}\n"
                        f"Type: {affix['type'].capitalize()}\n"
                        f"Drop chance (this tier): ~{chance:.2f}% "
                        f"(1 of {total_tiers} {affix['type']} tiers)"
                    )
                    self.cb_affix.setItemData(idx, tooltip, Qt.ItemDataRole.ToolTipRole)

    def _add_affix_header(self, text: str) -> None:
        self.cb_affix.addItem(text)
        item = self.cb_affix.model().item(self.cb_affix.count() - 1)
        item.setEnabled(False)

    def _on_affix_selected(self, text: str) -> None:
        self.selected_affix = text

    def _on_update_affixes_clicked(self) -> None:
        self.btn_update_affixes.setEnabled(False)
        self.btn_update_affixes.setText("Updating...")
        self.lbl_status.setText("Downloading...")

        def on_progress(msg: str) -> None:
            self.update_progress.emit(msg)

        def worker() -> None:
            try:
                self._update_result = update_affixes(on_progress)
                self._update_error = None
            except (RuntimeError, PermissionError) as e:
                self._update_error = e
            finally:
                self.update_finished.emit()

        threading.Thread(target=worker, daemon=True).start()

    def _on_update_finished(self) -> None:
        self.btn_update_affixes.setEnabled(True)
        self.btn_update_affixes.setText("Update DB")

        if self._update_error:
            QMessageBox.critical(self, "Error", str(self._update_error))
            self.lbl_status.setText("Update failed")
        else:
            self.reload_affix_combobox()
            res = self._update_result or 0
            self.lbl_status.setText(f"DB updated: {res} affixes")
            QMessageBox.information(self, "Success", "Affix database updated!")

    def _on_affix_text_changed(self, text: str) -> None:
        if not text:
            return

        model = self.cb_affix.model()
        for i in range(model.rowCount()):
            item_text = model.data(model.index(i, 0), Qt.ItemDataRole.DisplayRole)
            if item_text and item_text.lower() == text.lower():
                if self.cb_affix.currentIndex() != i:
                    self.cb_affix.blockSignals(True)
                    self.cb_affix.setCurrentIndex(i)
                    self.cb_affix.blockSignals(False)
                return

    def _set_calibrated_state(self, button: QPushButton, name: str, coords: tuple[int, int, int]) -> None:
        """Красит кнопку в зелёный и добавляет галочку после успешной калибровки."""
        x, y, size = coords
        button.setText(f"{name} ✓")
        button.setStyleSheet("""
            QPushButton {
                background-color: rgba(76, 175, 80, 0.25);
                border: 1px solid #4CAF50;
                border-radius: 4px;
                padding: 4px 8px;
            }
        """)
        button.setToolTip(f"Calibrated: ({x}, {y}), cell size: {size}px. Click to recalibrate.")

    def _set_uncalibrated_state(self, button: QPushButton, name: str, tooltip: str) -> None:
        """Сбрасывает кнопку в исходное состояние."""
        button.setText(name)
        button.setStyleSheet("")
        button.setToolTip(tooltip)

    def _set_click_through(self, enabled: bool) -> None:
        """Оставляет окно поверх экрана, но пропускает клики/наведение в игру."""
        was_visible = self.isVisible()
        if enabled:
            title = f"{self.WINDOW_TITLE} — CLICK-THROUGH ON (mouse passes to game)"
        else:
            title = self.WINDOW_TITLE
        self.lbl_title.setText(title)
        self.setWindowTitle(title)
        self.setWindowFlag(Qt.WindowType.WindowTransparentForInput, enabled)
        if was_visible:
            self.show()
            self.raise_()

    def eventFilter(self, obj, event):
        if event.type() == QEvent.Type.Enter:
            if obj == self.btn_calib_orb and self.stash_cell_info:
                self._show_preview(*self.stash_cell_info)
            elif obj == self.btn_calib_item and self.item_cell_info:
                self._show_preview(*self.item_cell_info)
        elif event.type() == QEvent.Type.Leave:
            self._hide_preview()
        return super().eventFilter(obj, event)

    def _show_preview(self, x: int, y: int, size: int) -> None:
        logger.info(f"Preview: x={x}, y={y}, size={size}, screen={self.screen().geometry()}")
        self._hide_preview()
        self.preview_widget = CellPreview(x, y, size)
        self.preview_widget.show()

    def _hide_preview(self) -> None:
        if self.preview_widget is not None:
            self.preview_widget.close()
            self.preview_widget = None

    def _on_base_type_changed(self) -> None:
        new_tag = self.cb_base_type.currentData()
        
        # 1. Сохраняем аффиксы текущей (старой) базы, если она была
        if self.last_base_tag is not None and self.last_base_tag != new_tag:
            self.affix_profiles[self.last_base_tag] = list(self.current_targets)
            logger.debug(f"Saved {len(self.current_targets)} affixes for {self.last_base_tag}")

        # 2. Очищаем UI
        affixes_to_remove = list(self.current_targets)
        for affix in affixes_to_remove:
            self._remove_affix_row(affix)

        # 3. Загружаем сохраненные аффиксы для новой базы
        if new_tag and new_tag in self.affix_profiles:
            for affix in self.affix_profiles[new_tag]:
                self.cb_affix.setCurrentText(affix)
                self._on_add_affix_clicked()
            logger.debug(f"Loaded {len(self.affix_profiles[new_tag])} affixes for {new_tag}")
        
        # 4. Запоминаем текущую базу
        self.last_base_tag = new_tag

    def _open_selector(self, target: str) -> None:
        # Сброс визуального состояния перед перекалибровкой
        if target == "stash":
            self._set_uncalibrated_state(self.btn_calib_orb, "Orb", "Calibrate currency cell. Scroll to resize, middle-click to confirm, right-click to cancel.")
        else:
            self._set_uncalibrated_state(self.btn_calib_item, "Item", "Calibrate item cell. Scroll to resize, middle-click to confirm, right-click to cancel.")
        
        selector = CellCalibrator()
        if not hasattr(self, '_current_selector'):
            self._current_selector = None
        self._current_selector = selector

        def on_calibration_finished(x: int, y: int, size: int) -> None:
            coords = (x, y, size)
            if target == "stash":
                self.stash_cell_info = coords
                self._set_calibrated_state(self.btn_calib_orb, "Orb", coords)
                self.show()
                self.raise_()
            else:
                self.item_cell_info = coords
                self._set_calibrated_state(self.btn_calib_item, "Item", coords)
                # Окно остаётся поверх экрана, но клики/наведение проходят сквозь него в игру
                # (см. _set_click_through). Вернём на передний план в _on_item_detect_finished.
                self._auto_detect_item()

        def on_calibration_cancelled() -> None:
            # Отмена калибровки: возвращаем прежнее состояние ячейки (если она
            # уже была откалибрована — зелёная галочка), иначе оставляем серым.
            if target == "stash":
                if self.stash_cell_info:
                    self._set_calibrated_state(self.btn_calib_orb, "Orb", self.stash_cell_info)
            elif self.item_cell_info:
                self._set_calibrated_state(self.btn_calib_item, "Item", self.item_cell_info)
            self.show()
            self.raise_()
            self._current_selector = None

        selector.calibration_finished.connect(on_calibration_finished)
        selector.calibration_cancelled.connect(on_calibration_cancelled)
        selector.show()

    def _auto_detect_item(self) -> None:
        """Hovers the item, copies it, and parses rarity/class/level in a thread."""
        if not self.item_cell_info:
            return
        ratio = self.screen().devicePixelRatio()
        ix, iy, isize = self.item_cell_info
        click_x = int((ix + isize // 2) * ratio)
        click_y = int((iy + isize // 2) * ratio)

        self._detect_result = None
        self._detect_error = None

        def worker() -> None:
            input_ctrl = InputController()
            clipboard = ClipboardReader()
            try:
                focus_game_window(DEFAULT_GAME_PROCESS_NAME)
                time.sleep(0.5)  # даём игре время сфокусироваться
                input_ctrl.hover_random_in((click_x, click_y, 1, 1))
                time.sleep(0.3)
                input_ctrl.press_shift()
                try:
                    clipboard.clear_clipboard()
                    input_ctrl.copy_item()
                    try:
                        text = clipboard.read_item_text()
                    except TimeoutError:
                        text = ""
                finally:
                    input_ctrl.release_shift()

                if not text:
                    self._detect_error = "Не удалось скопировать текст предмета."
                else:
                    logger.info("Item detect: copied %d chars", len(text))
                    self._detect_result = parse_item_text(text)
            except Exception as e:  # noqa: BLE001 — best-effort auto-detect
                logger.warning("Item detect failed: %s", e)
                self._detect_error = f"Ошибка при определении предмета: {e}"
            finally:
                self.item_detected.emit()

        # Окно остаётся поверх экрана, но клики/наведение уходят в игру.
        self._set_click_through(True)

        threading.Thread(target=worker, daemon=True).start()

    def _on_item_detect_finished(self) -> None:
        try:
            if self._detect_error:
                QMessageBox.warning(self, "Item detect", self._detect_error)
                return
            item = self._detect_result
            if item is None:
                return

            # 1. Редкость
            if item.rarity != "Rare":
                QMessageBox.warning(
                    self, "Rarity",
                    f"Предмет не Rare (редкость: {item.rarity}). "
                    "Chaos-крафт работает только с Rare-предметами.",
                )

            # 2. Уровень и тип защиты предмета (до выбора базы, чтобы фильтр применился)
            self.item_level = item.item_level
            self.item_defence = item.defence_components

            # 3. Тип предмета -> выбор в списке
            tag = item_class_to_tag(item.item_class)
            if tag is not None:
                idx = self.cb_base_type.findData(tag)
                if idx >= 0:
                    self.cb_base_type.setCurrentIndex(idx)

            # Применяем фильтр по уровню к списку аффиксов
            self.reload_affix_combobox()

            logger.info(
                "Item detect: class=%r tag=%r ilvl=%s rarity=%r",
                item.item_class, tag, item.item_level, item.rarity,
            )
            if item.item_level is None:
                self.lbl_status.setText(f"Предмет: {item.base_type}")
            else:
                self.lbl_status.setText(f"Предмет: {item.base_type} (ilvl {item.item_level})")
        finally:
            self._set_click_through(False)
            self.show()
            self.raise_()

    def _on_add_affix_clicked(self) -> None:
        affix_text = self.cb_affix.currentData()
        if not affix_text:
            affix_text = re.sub(r'\s*\(T\d+\)$', '', self.cb_affix.currentText().strip())
        
        if not affix_text or affix_text in self.current_targets:
            return

        # Динамические строки начинаются с 3-й (после Calibration, Base, Target)
        insert_row = 3 + len(self.current_targets)
        
        # Сдвигаем нижние элементы (орбы, кнопки) вниз
        self._shift_rows_down(insert_row)

        # Лейбл (колонка 0) — держит левую колонку выровненной
        target_label = QLabel(f"Target {len(self.current_targets) + 1}:")
        self.grid_layout.addWidget(target_label, insert_row, 0)

        # Поле ввода (ровно в колонку 1)
        line_edit = QLineEdit(affix_text)
        line_edit.setReadOnly(True)
        line_edit.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.grid_layout.addWidget(line_edit, insert_row, 1)

        # Кнопка удаления (ровно в колонку 3)
        remove_btn = QPushButton()
        remove_btn.setIcon(QIcon(str(get_resource_path("chaoscraft.assets", "x.svg"))))
        remove_btn.setIconSize(QSize(16, 16))
        remove_btn.setFixedSize(24, 24)
        remove_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        remove_btn.setToolTip("Remove target")
        remove_btn.setStyleSheet("QPushButton { border: none; }")
        remove_btn.clicked.connect(lambda checked=False, text=affix_text: self._remove_affix_row(text))
        self.grid_layout.addWidget(remove_btn, insert_row, 3, Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)

        self.current_targets.append(affix_text)
        self.cb_affix.setCurrentText("")
        self._update_window_size()

    def _remove_affix_row(self, affix_text: str) -> None:
        if affix_text not in self.current_targets:
            return
        self.current_targets.remove(affix_text)

        # Ищем строку с этим текстом (начиная с 3-й)
        for row in range(3, self.grid_layout.rowCount()):
            item = self.grid_layout.itemAtPosition(row, 1)
            if item and item.widget():
                widget = item.widget()
                if isinstance(widget, QLineEdit) and widget.text() == affix_text:
                    # Удаляем лейбл, поле и крестик. setParent(None) снимает виджет
                    # с экрана сразу — иначе deleteLater отложен и строка остаётся видимой.
                    self._remove_grid_widget(row, 0)
                    self._remove_grid_widget(row, 1)
                    self._remove_grid_widget(row, 3)

                    # Сдвигаем нижние элементы вверх
                    self._shift_rows_up(row)
                    break

        self._renumber_target_labels()
        self._update_window_size()

    def _remove_grid_widget(self, row: int, col: int) -> None:
        """Убирает виджет из сетки и немедленно снимает его с экрана."""
        item = self.grid_layout.itemAtPosition(row, col)
        if item and item.widget():
            widget = item.widget()
            self.grid_layout.removeWidget(widget)
            widget.setParent(None)
            widget.deleteLater()

    def _renumber_target_labels(self) -> None:
        """Перенумеровывает лейблы динамических строк Target 1..N по порядку."""
        n = 0
        for row in range(3, self.grid_layout.rowCount()):
            item = self.grid_layout.itemAtPosition(row, 1)
            if item and isinstance(item.widget(), QLineEdit):
                n += 1
                label_item = self.grid_layout.itemAtPosition(row, 0)
                if label_item and isinstance(label_item.widget(), QLabel):
                    label_item.widget().setText(f"Target {n}:")
        
    def _shift_rows_down(self, start_row: int) -> None:
        # Идем снизу вверх, чтобы не затереть элементы
        for r in range(self.grid_layout.rowCount() - 1, start_row - 1, -1):
            for c in range(4):
                item = self.grid_layout.itemAtPosition(r, c)
                if item:
                    widget = item.widget()
                    layout = item.layout()
                    if widget:
                        self.grid_layout.removeWidget(widget)
                        self.grid_layout.addWidget(widget, r + 1, c)
                    elif layout:
                        self.grid_layout.removeItem(layout)
                        self.grid_layout.addLayout(layout, r + 1, c)

    def _shift_rows_up(self, start_row: int) -> None:
        for r in range(start_row + 1, self.grid_layout.rowCount()):
            for c in range(4):
                item = self.grid_layout.itemAtPosition(r, c)
                if item:
                    widget = item.widget()
                    layout = item.layout()
                    if widget:
                        self.grid_layout.removeWidget(widget)
                        self.grid_layout.addWidget(widget, r - 1, c)
                    elif layout:
                        self.grid_layout.removeItem(layout)
                        self.grid_layout.addLayout(layout, r - 1, c)

    def _refresh_layout(self) -> None:
        """Сбрасывает закэшированный sizeHint у вложенного контента и пересчитывает компоновку."""
        central = self.centralWidget()
        root_layout = central.layout()
        for child in central.findChildren(
            QWidget, options=Qt.FindChildOption.FindDirectChildrenOnly
        ):
            child.updateGeometry()
        root_layout.invalidate()
        root_layout.activate()

    def _update_window_size(self) -> None:
        # Заставляем Qt немедленно пересчитать размеры
        self._refresh_layout()
        
        # Сбрасываем ограничения высоты (ширина зафиксирована в __init__)
        self.setMinimumHeight(0)
        self.setMaximumHeight(16777215)
        
        # Получаем точный размер контента и ресайзим
        target_height = self.centralWidget().layout().sizeHint().height()
        self.resize(self.width(), target_height)
      
    def _get_settings_path(self) -> str:
        # 1. Если запущены как .exe (PyInstaller)
        if getattr(sys, 'frozen', False):
            exe_dir = os.path.dirname(sys.executable)
            settings_path = os.path.join(exe_dir, "chaoscraft_settings.json")
            try:
                with open(settings_path, "a", encoding="utf-8"):
                    pass
                return settings_path
            except (PermissionError, OSError):
                appdata = os.environ.get("APPDATA", os.path.expanduser("~"))
                app_dir = os.path.join(appdata, "ChaosCraft")
                os.makedirs(app_dir, exist_ok=True)
                return os.path.join(app_dir, "chaoscraft_settings.json")

        # 3. Запуск из исходников — корень проекта
        return os.path.join(os.getcwd(), "chaoscraft_settings.json")

    def _save_settings(self) -> None:
        settings = {
            "stash_cell_info": self.stash_cell_info,
            "base_type_index": self.cb_base_type.currentIndex(),
            "current_targets": self.current_targets,
            "max_currency": self.spin_max_currency.value(),
            "affix_profiles": self.affix_profiles,
        }
        path = self._get_settings_path()
        temp_path = path + ".tmp"
        try:
            with open(temp_path, "w", encoding="utf-8") as f:
                json.dump(settings, f, indent=4)
            os.replace(temp_path, path)
            logger.info("Settings saved.")
        except (OSError, TypeError) as e:
            logger.error("Failed to save settings: %s", e)

    def _load_settings(self) -> None:
        path = self._get_settings_path()
        if not os.path.exists(path):
            return
        
        try:
            with open(path, "r", encoding="utf-8") as f:
                settings = json.load(f)
            
            if "affix_profiles" in settings:
                self.affix_profiles = settings["affix_profiles"]

            # 1. Загрузка калибровки
            if settings.get("stash_cell_info"):
                self.stash_cell_info = tuple(settings["stash_cell_info"])
                self._set_calibrated_state(self.btn_calib_orb, "Orb", self.stash_cell_info)
            
            # 2. Загрузка базового типа (блокируем сигналы, чтобы не сбросить аффиксы)
            if "base_type_index" in settings:
                self.cb_base_type.blockSignals(True)
                self.cb_base_type.setCurrentIndex(settings["base_type_index"])
                self.cb_base_type.blockSignals(False)
                self.reload_affix_combobox()  # Обновляем список аффиксов под базу
                self.last_base_tag = self.cb_base_type.currentData()
            
            # 3. Загрузка лимита орбов
            if "max_currency" in settings:
                self.spin_max_currency.setValue(settings["max_currency"])
            
            # 4. Восстановление добавленных аффиксов
            if settings.get("current_targets"):
                for affix in settings["current_targets"]:
                    self.cb_affix.setCurrentText(affix) # Ставим в комбобокс
                    self._on_add_affix_clicked()        # Добавляем в список
            
            logger.info("Settings loaded.")
        except (OSError, ValueError) as e:
            logger.error("Failed to load settings: %s", e)

    def _on_start(self) -> None:
        # 1. Берем все аффиксы из списка
        target_affixes = list(self.current_targets)

        # 2. Берем аффикс из комбобокса (если он там есть)
        cb_affix = self.cb_affix.currentData()
        if not cb_affix:
            # Если пользователь ввел текст вручную, очищаем от (T1)
            cb_affix = re.sub(r'\s*\(T\d+\)$', '', self.cb_affix.currentText().strip())

        # 3. Объединяем, если такого аффикса еще нет в списке
        if cb_affix and cb_affix not in target_affixes:
            target_affixes.append(cb_affix)

        # 4. Проверка, что все готово
        if not self.stash_cell_info or not self.item_cell_info or not target_affixes:
            QMessageBox.warning(self, "Error", "Please calibrate both cells and enter a target affix.")
            return

        # --- DPI Scaling и вычисление центров ---
        ratio = self.screen().devicePixelRatio()
        
        # Стэш
        sx, sy, ssize = self.stash_cell_info
        st_x = int((sx + ssize // 2) * ratio)
        st_y = int((sy + ssize // 2) * ratio)
        
        # Инвентарь
        ix, iy, isize = self.item_cell_info
        it_x = int((ix + isize // 2) * ratio)
        it_y = int((iy + isize // 2) * ratio)

        logger.info(f"DPI: {ratio} | Stash click: ({st_x}, {st_y}) | Item click: ({it_x}, {it_y})")

        config = Config(
            stash_region=(st_x, st_y, 1, 1), # Передаем 1x1 пиксель в центре ячейки
            item_region=(it_x, it_y, 1, 1),
            target_affixes=target_affixes,
            max_currency=self.spin_max_currency.value()
        )
        
        input_ctrl = InputController()
        clipboard_reader = ClipboardReader()
        self.service = CraftingService(config, input_ctrl, clipboard_reader)

        self.btn_start.setEnabled(False)
        self.btn_stop.setEnabled(True)
        self.lbl_status.setText("Переключитесь в игру! Старт через 3 сек...")

        # Окно остаётся поверх экрана, но клики уходят в игру.
        self._set_click_through(True)

        # Регистрируем глобальный стоп-хоткей (работает даже при click-through).
        try:
            import keyboard
            self._stop_hotkey_handle = keyboard.add_hotkey(config.stop_hotkey, self.stop_requested.emit)
        except Exception:
            logger.warning(
                "Не удалось зарегистрировать %s-хоткей (нужны права?). Фолбэк — опрос в цикле.",
                DEFAULT_STOP_HOTKEY.upper(),
                exc_info=True,
            )
            self._stop_hotkey_handle = None
            self.lbl_status.setText(
                f"⚠ {DEFAULT_STOP_HOTKEY.upper()}-хоткей недоступен (нет прав) — остановка не гарантирована."
            )

        thread = threading.Thread(target=self._run_service_wrapper, daemon=True)
        try:
            thread.start()
        except Exception:
            logger.exception("Не удалось запустить поток крафта")
            self._set_click_through(False)
            self.service = None
            if self._stop_hotkey_handle is not None:
                try:
                    import keyboard
                    keyboard.remove_hotkey(self._stop_hotkey_handle)
                except Exception:
                    logger.warning("Не удалось снять стоп-хоткей.", exc_info=True)
                self._stop_hotkey_handle = None
            self.btn_start.setEnabled(True)
            self.btn_stop.setEnabled(False)
            self.lbl_status.setText("Ошибка запуска крафта — поток не стартовал.")
            return

    def _on_stop(self) -> None:
        if self.service:
            self.lbl_status.setText("Остановка...")
            self.service.stop()

    def _run_service_wrapper(self) -> None:
        if self.service is None:
            logger.error("Service thread started with no service instance")
            self.service_finished.emit(
                CraftResult(
                    reason=StopReason.ERROR,
                    attempts=0,
                    currency_spent=0,
                    elapsed_seconds=0.0,
                    final_item=None,
                )
            )
            return
        try:
            result = self.service.run()
            self.service_finished.emit(result)
        except Exception:
            logger.exception("Service thread crashed")
            error_result = CraftResult(
                reason=StopReason.ERROR,
                attempts=0,
                currency_spent=0,
                elapsed_seconds=0.0,
                final_item=None
            )
            self.service_finished.emit(error_result)

    def _on_service_finished(self, result: CraftResult) -> None:
        try:
            logger.debug("DEBUG: _on_service_finished вызван! Reason: %s", result.reason)
            self.btn_start.setEnabled(True)
            self.btn_stop.setEnabled(False)

            if result.reason == StopReason.ERROR:
                self.lbl_status.setText("Произошла ошибка")
            else:
                if result.reason == StopReason.TARGET_FOUND:
                    self.sound_service.play_success()
                self.lbl_status.setText(
                    f"Готово! Попыток: {result.attempts}, Орбов: {result.currency_spent}"
                )
        finally:
            if self._stop_hotkey_handle is not None:
                try:
                    import keyboard
                    keyboard.remove_hotkey(self._stop_hotkey_handle)
                except Exception:
                    logger.warning("Не удалось снять стоп-хоткей.", exc_info=True)
                self._stop_hotkey_handle = None
            self._set_click_through(False)
            self.raise_()
            self.activateWindow()

    def _toggle_logs(self) -> None:
        if self.log_text.isVisible():
            self.log_text.hide()
            self.btn_toggle_logs.setIcon(self._icon_chevron_down)
        else:
            self.log_text.show()
            self.btn_toggle_logs.setIcon(self._icon_chevron_up)
        
        self._refresh_layout()
        self.setMinimumHeight(0)
        self.setMaximumHeight(16777215)
        target_height = self.centralWidget().layout().sizeHint().height()
        self.resize(self.width(), target_height)

    def closeEvent(self, event) -> None:
        # Останавливаем крафт (сервис отпустит Shift в finally) и снимаем глобальный хоткей,
        # чтобы колбэк стоп-хоткея не эмитил сигнал в уничтожаемый QObject.
        if self.service:
            self.service.stop()
        if self._stop_hotkey_handle is not None:
            try:
                import keyboard
                keyboard.remove_hotkey(self._stop_hotkey_handle)
            except Exception:
                logger.warning("Не удалось снять стоп-хоткей при закрытии.", exc_info=True)
            self._stop_hotkey_handle = None
        self._save_settings()
        super().closeEvent(event)


if __name__ == "__main__":
    app = QApplication(sys.argv)
    apply_dark_theme(app)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())