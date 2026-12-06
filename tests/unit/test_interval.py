import pytest
from unittest.mock import patch
from chaoscraft.io.interval import human_delay


def test_human_delay_valid_range():
    """Tests that human_delay calls time.sleep with a value in the correct range."""
    with patch("time.sleep") as mock_sleep:
        with patch("random.randint", return_value=450) as mock_randint:
            human_delay(min_ms=400, max_ms=500)

            # Check if randint was called with correct range
            mock_randint.assert_called_once_with(400, 500)
            # Check if sleep was called with 0.45 seconds (450 / 1000)
            mock_sleep.assert_called_once_with(0.45)


def test_human_delay_invalid_range():
    """Tests that human_delay raises ValueError when min_ms > max_ms."""
    with pytest.raises(ValueError, match="min_ms \(400\) cannot be greater than max_ms \(300\)"):
        human_delay(min_ms=400, max_ms=300)


def test_human_delay_exact_bounds():
    """Tests that human_delay works with exact bounds."""
    with patch("time.sleep") as mock_sleep:
        with patch("random.randint", return_value=400) as mock_randint:
            human_delay(min_ms=400, max_ms=500)
            mock_randint.assert_called_once_with(400, 500)
            mock_sleep.assert_called_once_with(0.4)
