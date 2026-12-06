from dataclasses import FrozenInstanceError

import pytest

from chaoscraft.domain.models import CraftResult, Item, StopReason


def test_item_is_frozen():
    item = Item(name="Test", base_type="Sword", rarity="Rare", affixes=("Affix1",))
    with pytest.raises(FrozenInstanceError):
        item.name = "New Name"


def test_stop_reason_values():
    assert StopReason.TARGET_FOUND.value == "target_found"
    assert StopReason.OUT_OF_CURRENCY.value == "out_of_currency"
    assert StopReason.USER_STOPPED.value == "user_stopped"
    assert StopReason.ERROR.value == "error"
    assert len(StopReason) == 4


def test_item_affixes_is_tuple():
    item = Item(name="Test", base_type="Sword", rarity="Rare", affixes=("Affix1",))
    assert isinstance(item.affixes, tuple)


def test_craft_result_is_mutable():
    reason = StopReason.TARGET_FOUND
    item = None
    result = CraftResult(
        reason=reason, attempts=1, currency_spent=10, elapsed_seconds=5.0, final_item=item
    )
    result.attempts = 2
    assert result.attempts == 2
