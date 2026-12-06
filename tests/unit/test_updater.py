from chaoscraft.data.updater import convert_repow_to_internal


def _mod(spawn_weights, **overrides):
    mod = {
        "domain": "item",
        "generation_type": "prefix",
        "text": "test",
        "name": "Test",
        "spawn_weights": spawn_weights,
        "is_essence_only": False,
        "groups": [],
    }
    mod.update(overrides)
    return mod


def test_defence_tag_expands_to_armour_slots():
    raw = {
        "TestArmour": _mod(
            [
                {"tag": "str_armour", "weight": 1},
                {"tag": "default", "weight": 0},
            ],
            text="% increased Armour",
        )
    }
    converted = convert_repow_to_internal(raw)
    assert len(converted) == 1
    classes = set(converted[0]["item_classes"])
    assert {"body_armour", "helmet", "gloves", "boots", "shield"} <= classes


def test_weapon_tag_expands_to_weapon_slots():
    raw = {
        "TestWeapon": _mod(
            [
                {"tag": "weapon", "weight": 1},
                {"tag": "default", "weight": 0},
            ],
            text="% increased Physical Damage",
        )
    }
    converted = convert_repow_to_internal(raw)
    assert len(converted) == 1
    classes = set(converted[0]["item_classes"])
    assert "wand" in classes and "bow" in classes and "spear" in classes


def test_unique_generation_type_is_filtered_out():
    raw = {
        "UniqueOnly": _mod(
            [{"tag": "ring", "weight": 1}],
            generation_type="unique",
            text="unique-only mod",
        ),
        "Prefix": _mod(
            [{"tag": "ring", "weight": 1}],
            generation_type="prefix",
            text="prefix mod",
        ),
    }
    converted = convert_repow_to_internal(raw)
    ids = {c["id"] for c in converted}
    assert "Prefix" in ids
    assert "UniqueOnly" not in ids


def test_one_hand_weapon_tag_excludes_two_hand_slots():
    raw = {
        "TestOneHand": _mod(
            [
                {"tag": "one_hand_weapon", "weight": 1},
                {"tag": "default", "weight": 0},
            ],
            text="Adds Physical Damage",
        )
    }
    converted = convert_repow_to_internal(raw)
    assert len(converted) == 1
    classes = set(converted[0]["item_classes"])
    assert "wand" in classes and "flail" in classes
    assert "staff" not in classes and "bow" not in classes
