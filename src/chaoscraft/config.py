import json
import logging
import os
import sys
from dataclasses import asdict, dataclass
from importlib.resources import files
from pathlib import Path


def get_resource_path(package: str, resource: str) -> Path:
    """Get absolute path to resource using importlib.resources."""
    return Path(str(files(package) / resource))

logger = logging.getLogger(__name__)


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
    stop_hotkey: str = "f9"
    game_process_name: str = "PathOfExileSteam.exe"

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


def save(config: Config, path: Path) -> None:
    """Saves the config to a JSON file atomically."""
    temp_path = path.with_suffix(".tmp")
    try:
        # Convert dataclass to dict for JSON serialization
        data = asdict(config)
        # json.dump serializes tuples as JSON arrays; load() converts them back to tuples for region fields
        with open(temp_path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=4)

        os.replace(temp_path, path)
        logger.info("Configuration saved successfully to %s", path)
    except Exception as e:
        if temp_path.exists():
            temp_path.unlink()
        logger.error("Failed to save configuration: %s", e)
        raise


def load(path: Path) -> Config:
    """Loads the config from a JSON file and restores tuple types."""
    if not path.exists():
        logger.error("Configuration file not found: %s", path)
        raise FileNotFoundError(f"No configuration file at {path}")

    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)

        # Convert lists back to tuples for region fields
        data["stash_region"] = tuple(data["stash_region"])
        data["item_region"] = tuple(data["item_region"])

        config = Config(**data)
        logger.info("Configuration loaded successfully from %s", path)
        return config
    except (json.JSONDecodeError, KeyError, TypeError, ValueError) as e:
        logger.error("Failed to parse configuration file %s: %s", path, e)
        raise ValueError(f"Invalid configuration format in {path}: {e}") from e
