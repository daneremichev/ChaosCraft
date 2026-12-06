import pytest

from chaoscraft.domain.craft_logic import decide_stop, is_target_affix_present
from chaoscraft.domain.models import Item, StopReason


@pytest.mark.parametrize(
    "item_affixes, target_affixes, expected",
    [
        # Strict tier match: the item's tier range must equal the target's range
        (("+7(5-8) to Strength",), ["+(5-8) to [Strength|Strength]"], True),
        (("+12(10-14) to Strength",), ["+(5-8) to [Strength|Strength]"], False),  # other tier
        (("17(15-18)% increased Armour",), ["(15-18)% increased [Armour|Armour]"], True),
        (("8(5-8)% increased Armour",), ["(15-18)% increased [Armour|Armour]"], False),  # other tier
        (("Adds 2(2-4) to 6(5-8) Physical Damage",), ["Adds (2-4) to (5-8) [Physical|Physical] Damage"], True),
        (("Adds 2(2-4) to 6(5-8) Physical Damage",), ["Adds (1-2) to (4-5) [Physical|Physical] Damage"], False),
        # No range in target -> structural match by stat name only
        (("+12 to maximum Mana",), ["maximum Mana"], True),
        (("+12 TO MAXIMUM MANA",), ["maximum mana"], True),
        (("+10 Life", "+5 Fire Resistance"), ["Life"], True),
        (("+12(10-14) to maximum Mana",), ["maximum Mana"], True),
        # Empty / no match
        (("+12 to maximum Mana",), [], False),
        (("+12 to maximum Mana",), ["not an affix"], False),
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
