from unittest.mock import MagicMock, patch

import pytest

from chaoscraft.config import Config
from chaoscraft.domain.models import StopReason
from chaoscraft.services.crafting_service import CraftingService


@pytest.fixture
def mock_input_ctrl():
    mock = MagicMock()
    mock.is_stop_hotkey_pressed.return_value = False
    return mock


@pytest.fixture
def mock_clipboard():
    return MagicMock()


@pytest.fixture
def config():
    return Config(
        stash_region=(10, 10, 50, 50),
        item_region=(60, 60, 110, 110),
        target_affixes=["Life"],
        max_currency=10,
    )


def test_crafting_service_success(mock_input_ctrl, mock_clipboard, config):
    with (
        patch("chaoscraft.services.crafting_service.human_delay"),
        patch("chaoscraft.services.crafting_service.time.sleep"),
        patch("chaoscraft.services.crafting_service.focus_game_window", return_value=1),
        patch("chaoscraft.services.crafting_service.is_window_focused", return_value=True),
    ):
        mock_clipboard.get_clipboard_text.side_effect = [
            "Rarity: Magic\nItem Name\nBase Type\n--------\n{ Prefix Modifier}\n+10 to Strength",
            "Rarity: Magic\nItem Name\nBase Type\n--------\n{ Suffix Modifier}\n+20 to Intelligence",
            "Rarity: Magic\nItem Name\nBase Type\n--------\n{ Prefix Modifier}\n+50 to Maximum Life",
        ]
        service = CraftingService(config, mock_input_ctrl, mock_clipboard)
        result = service.run()
        assert result.reason == StopReason.TARGET_FOUND
        assert result.attempts == 3


def test_crafting_service_shift_lifecycle(mock_input_ctrl, mock_clipboard, config):
    with (
        patch("chaoscraft.services.crafting_service.human_delay"),
        patch("chaoscraft.services.crafting_service.time.sleep"),
        patch("chaoscraft.services.crafting_service.focus_game_window", return_value=1),
        patch("chaoscraft.services.crafting_service.is_window_focused", return_value=True),
    ):
        mock_clipboard.get_clipboard_text.return_value = (
            "Rarity: Magic\nItem Name\nBase Type\n--------\n{ Prefix Modifier}\n+50 to Maximum Life"
        )
        service = CraftingService(config, mock_input_ctrl, mock_clipboard)
        service.run()

        assert mock_input_ctrl.press_shift.call_count == 1
        assert mock_input_ctrl.right_click_random_in.call_count == 1
        assert mock_input_ctrl.release_shift.call_count == 1


def test_crafting_service_max_currency_exhaustion(mock_input_ctrl, mock_clipboard, config):
    with (
        patch("chaoscraft.services.crafting_service.human_delay"),
        patch("chaoscraft.services.crafting_service.time.sleep"),
        patch("chaoscraft.services.crafting_service.focus_game_window", return_value=1),
        patch("chaoscraft.services.crafting_service.is_window_focused", return_value=True),
    ):
        config.max_currency = 2
        mock_clipboard.get_clipboard_text.side_effect = [
            "Rarity: Magic\nItem Name\nBase Type\n--------\n{ Prefix Modifier}\n+10 to Strength",
            "Rarity: Magic\nItem Name\nBase Type\n--------\n{ Suffix Modifier}\n+20 to Intelligence",
        ]
        service = CraftingService(config, mock_input_ctrl, mock_clipboard)
        result = service.run()
        assert result.reason == StopReason.OUT_OF_CURRENCY
        assert result.attempts == 2
