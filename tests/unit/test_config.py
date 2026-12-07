import pytest

from chaoscraft.config import Config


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
