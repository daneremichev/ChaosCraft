import pytest

from chaoscraft.domain.craft_logic import decide_stop, is_target_affix_present
from chaoscraft.domain.models import Item, StopReason


@pytest.mark.parametrize(
    "item_affixes, target_affixes, expected",
    [
        (("+12 to maximum Mana",), ["maximum Mana"], True),  # Exact match (after cleaning)
        (("+12 TO MAXIMUM MANA",), ["maximum mana"], True),  # Case insensitive
        (("+10 Life", "+5 Fire Resistance"), ["Life"], True),  # Substring
        (("+12(10-14) to maximum Mana",), ["maximum Mana"], True),  # Ignoring parentheses
        (("+12 to Strength",), ["+(5-8) to [Strength|Strength]"], True),  # RePoE template
        (("Adds 6 to 9 Fire Damage",), ["Adds (5-7) to (8-10) [FireDamage|Fire Damage]"], True),  # RePoE template
        (("+12 to maximum Mana",), [], False),  # Empty target
        (("+12 to maximum Mana",), ["not an affix"], False),  # No match
    ],
)
def test_is_target_affix_present(item_affixes, target_affixes, expected):
    item = Item(name="Test", base_type="Wand", rarity="Rare", affixes=item_affixes)
    assert is_target_affix_present(item, target_affixes) == expected


def test_decide_stop_user_requested():
    item = Item(name="Test", base_type="Wand", rarity="Rare", affixes=("+10 Mana",))
    # Even if currency is 0 and target found, user stop has highest priority
    assert decide_stop(item, ["Mana"], 0, True) == StopReason.USER_STOPPED


def test_decide_stop_out_of_currency():
    item = Item(name="Test", base_type="Wand", rarity="Rare", affixes=("+10 Mana",))
    # Even if target is found, out of currency has higher priority than target found
    assert decide_stop(item, ["Mana"], 0, False) == StopReason.OUT_OF_CURRENCY


def test_decide_stop_target_found():
    item = Item(name="Test", base_type="Wand", rarity="Rare", affixes=("+10 Mana",))
    assert decide_stop(item, ["Mana"], 100, False) == StopReason.TARGET_FOUND


def test_decide_stop_continue():
    item = Item(name="Test", base_type="Wand", rarity="Rare", affixes=("+10 Mana",))
    assert decide_stop(item, ["Fire Resistance"], 100, False) is None
