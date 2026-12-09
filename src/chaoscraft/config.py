import logging
import sys
from dataclasses import dataclass
from importlib.resources import files
from pathlib import Path


def get_resource_path(package: str, resource: str) -> Path:
    """Get absolute path to resource using importlib.resources."""
    return Path(str(files(package) / resource))


logger = logging.getLogger(__name__)

# Единственный источник истины для клавиши остановки крафта.
DEFAULT_STOP_HOTKEY = "f9"

# Единственный источник истины для имени процесса игры по умолчанию.
DEFAULT_GAME_PROCESS_NAME = "PathOfExileSteam.exe"


def get_user_affix_path() -> Path:
    """Get path to the user-writable affix database."""
    if getattr(sys, "frozen", False):
        base = Path(sys.executable).parent
    else:
        # In dev mode, base is project root (src/chaoscraft/../../)
        # Current file is src/chaoscraft/config.py
        base = Path(__file__).resolve().parents[2]
    return base / "data" / "affixes" / "poe2_current.json"


def get_log_path() -> Path:
    """Get the path to the log file (next to the exe in frozen mode)."""
    if getattr(sys, "frozen", False):
        base = Path(sys.executable).parent
    else:
        base = Path(__file__).resolve().parents[2]
    return base / "chaoscraft.log"


@dataclass
class Config:
    stash_region: tuple[int, int, int, int]
    item_region: tuple[int, int, int, int]
    target_affixes: list[str]
    max_currency: int | None = None
    interval_min_ms: int = 400
    interval_max_ms: int = 500
    stop_hotkey: str = DEFAULT_STOP_HOTKEY
    game_process_name: str = DEFAULT_GAME_PROCESS_NAME

    def __post_init__(self) -> None:
        if self.max_currency is not None and self.max_currency <= 0:
            raise ValueError(f"max_currency must be > 0, got {self.max_currency}")
        if self.interval_min_ms < 400:
            raise ValueError(f"interval_min_ms must be >= 400, got {self.interval_min_ms}")
        if self.interval_max_ms <= self.interval_min_ms:
            raise ValueError(
                f"interval_max_ms ({self.interval_max_ms}) must be > interval_min_ms ({self.interval_min_ms})"
            )
        for name, region in [("stash_region", self.stash_region), ("item_region", self.item_region)]:
            if not isinstance(region, tuple) or len(region) != 4:
                raise ValueError(f"{name} must be a tuple of 4 integers, got {type(region).__name__}({len(region)})")
            if not all(isinstance(x, int) and x > 0 for x in region):
                raise ValueError(f"{name} elements must be positive integers: {region}")

        if not self.target_affixes:
            raise ValueError("target_affixes cannot be empty")
