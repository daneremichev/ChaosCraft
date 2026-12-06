import pytest
from unittest.mock import MagicMock, patch
from chaoscraft.config import Config
from chaoscraft.services.crafting_service import CraftingService
from chaoscraft.domain.models import StopReason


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
        target_affix="Life",
        max_currency=10
    )


def test_crafting_service_success(mock_input_ctrl, mock_clipboard, config):
    with patch("chaoscraft.services.crafting_service.human_delay"):
        with patch("chaoscraft.services.crafting_service.time.sleep"):
            # ВАЖНО: Добавлен разделитель -------- для парсера
            mock_clipboard.read_item_text.side_effect = [
                "Rarity: Magic\nItem Name\nBase Type\n--------\n{ Prefix Modifier}\n+10 to Strength",
                "Rarity: Magic\nItem Name\nBase Type\n--------\n{ Suffix Modifier}\n+20 to Intelligence",
                "Rarity: Magic\nItem Name\nBase Type\n--------\n{ Prefix Modifier}\n+50 to Maximum Life"
            ]
            service = CraftingService(config, mock_input_ctrl, mock_clipboard)
            result = service.run()
            assert result.reason == StopReason.TARGET_FOUND
            assert result.attempts == 3


def test_crafting_service_shift_lifecycle(mock_input_ctrl, mock_clipboard, config):
    with patch("chaoscraft.services.crafting_service.human_delay"):
        with patch("chaoscraft.services.crafting_service.time.sleep"):
            mock_clipboard.read_item_text.return_value = "Rarity: Magic\nItem Name\nBase Type\n--------\n{ Prefix Modifier}\n+10 to Strength"
            service = CraftingService(config, mock_input_ctrl, mock_clipboard)
            service.stop() # Имитируем остановку ДО начала цикла
            service.run()
            
            assert mock_input_ctrl.press_shift.call_count == 1
            assert mock_input_ctrl.right_click_random_in.call_count == 1
            assert mock_input_ctrl.release_shift.call_count == 1


def test_crafting_service_max_currency_exhaustion(mock_input_ctrl, mock_clipboard, config):
    with patch("chaoscraft.services.crafting_service.human_delay"):
        with patch("chaoscraft.services.crafting_service.time.sleep"):
            config.max_currency = 2
            # ВАЖНО: Добавлен разделитель -------- для парсера
            mock_clipboard.read_item_text.side_effect = [
                "Rarity: Magic\nItem Name\nBase Type\n--------\n{ Prefix Modifier}\n+10 to Strength",
                "Rarity: Magic\nItem Name\nBase Type\n--------\n{ Suffix Modifier}\n+20 to Intelligence"
            ]
            service = CraftingService(config, mock_input_ctrl, mock_clipboard)
            result = service.run()
            assert result.reason == StopReason.OUT_OF_CURRENCY
            assert result.attempts == 2