from pathlib import Path

import pytest

from chaoscraft.config import Config, load, save


def test_round_trip_save_load(tmp_path: Path) -> None:
    """Test that saving and loading a config preserves all values and types."""
    original_config = Config(
        stash_region=(10, 20, 30, 40),
        item_region=(50, 60, 70, 80),
        target_affixes=["Life"],
        interval_min_ms=450,
        interval_max_ms=550,
        stop_hotkey="p",
    )
    config_file = tmp_path / "config.json"

    save(original_config, config_file)
    loaded_config = load(config_file)

    assert loaded_config == original_config
    # Crucial: check that regions are tuples, not lists
    assert isinstance(loaded_config.stash_region, tuple)
    assert isinstance(loaded_config.item_region, tuple)


def test_invalid_interval_min() -> None:
    """Test that interval_min_ms < 400 raises ValueError."""
    with pytest.raises(ValueError, match="interval_min_ms must be >= 400"):
        Config(
            stash_region=(1, 2, 3, 4),
            item_region=(5, 6, 7, 8),
            target_affixes=["test"],
            interval_min_ms=399,
        )


def test_invalid_interval_max() -> None:
    """Test that interval_max_ms <= interval_min_ms raises ValueError."""
    with pytest.raises(ValueError, match="must be > interval_min_ms"):
        Config(
            stash_region=(1, 2, 3, 4),
            item_region=(5, 6, 7, 8),
            target_affixes=["test"],
            interval_min_ms=500,
            interval_max_ms=500,
        )


def test_invalid_region_size() -> None:
    """Test that a region with wrong number of elements raises ValueError."""
    with pytest.raises(ValueError, match="must be a tuple of 4 integers"):
        Config(
            stash_region=(1, 2, 3),  # Only 3 elements
            item_region=(5, 6, 7, 8),
            target_affixes=["test"],
        )


def test_empty_target_affix() -> None:
    """Test that an empty target_affixes raises ValueError."""
    with pytest.raises(ValueError, match="target_affixes cannot be empty"):
        Config(
            stash_region=(1, 2, 3, 4),
            item_region=(5, 6, 7, 8),
            target_affixes=[],
        )


def test_load_nonexistent_file() -> None:
    """Test that loading a non-existent file raises FileNotFoundError."""
    with pytest.raises(FileNotFoundError):
        load(Path("non_existent_config.json"))
