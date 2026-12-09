from pathlib import Path

from chaoscraft.domain.item_parser import item_class_to_tag, parse_item_text
from chaoscraft.domain.models import is_defence_compatible


def test_parse_item_text_gale_spire():
    fixture_path = Path("tests/fixtures/gale_spire.txt")
    raw_text = fixture_path.read_text()
    
    item = parse_item_text(raw_text)
    
    assert item.name == "Gale Spire"
    assert item.base_type == "Bone Wand"
    assert item.rarity == "Rare"
    assert item.item_class == "Wands"
    assert item.item_level == 21
    assert item.defence_components == frozenset()
    
    expected_affixes = (
        "+12(10-14) to maximum Mana",
        "Gain 16(16-18)% of Damage as Extra Fire Damage",
        "52(45-54)% increased Spell Damage",
        "+2 to Level of all Physical Spell Skills",
        "35(34-39)% increased Critical Hit Chance for Spells",
        "11(9-12)% increased Cast Speed"
    )
    
    assert isinstance(item.affixes, tuple)
    assert len(item.affixes) > 0
    assert item.affixes == expected_affixes

def test_parse_item_text_plague_fist():
    fixture_path = Path("tests/fixtures/plague_fist.txt")
    raw_text = fixture_path.read_text()
    item = parse_item_text(raw_text)
    assert item.name == "Plague Fist"
    assert item.base_type == "Stitched Gloves"
    assert item.rarity == "Rare"
    assert item.item_class == "Gloves"
    assert item.item_level == 23
    assert item.defence_components == frozenset({"int"})
    expected_affixes = (
        "16(14-20)% increased Energy Shield\n+15(11-19) to maximum Life",
        "+31(25-34) to maximum Mana",
        "Adds 2(2-4) to 6(5-8) Physical Damage to Attacks",
        "+6(6-10)% to Fire Resistance",
        "Leech 6.74(6-6.9)% of Physical Attack Damage as Life",
        "Gain 6(4-6) Life per enemy killed"
    )
    assert item.affixes == expected_affixes

def test_parse_item_text_damnation_keep():
    fixture_path = Path("tests/fixtures/damnation_keep.txt")
    raw_text = fixture_path.read_text()
    item = parse_item_text(raw_text)
    assert item.name == "Damnation Keep"
    assert item.base_type == "Maraketh Cuirass"
    assert item.rarity == "Rare"
    assert item.item_class == "Body Armours"
    assert item.item_level == 24
    assert item.defence_components == frozenset({"str"})
    expected_affixes = (
        "+72(57-77) to Armour",
        "+20(20-29) to maximum Life",
        "+5(5-9) to Armour\n12(6-13)% increased Armour",
        "+8(6-10)% to Lightning Resistance",
        "1.4(1-2) Life Regeneration per second",
        "15% reduced Attribute Requirements"
    )
    assert item.affixes == expected_affixes

def test_parse_item_text_brimstone_idol():
    fixture_path = Path("tests/fixtures/brimstone_idol.txt")
    raw_text = fixture_path.read_text()
    item = parse_item_text(raw_text)
    assert item.name == "Brimstone Idol"
    assert item.base_type == "Solar Amulet"
    assert item.rarity == "Rare"
    assert item.item_class == "Amulets"
    assert item.item_level == 79
    assert item.defence_components == frozenset()
    expected_affixes = (
        "26(23-26)% increased Spell Damage",
    )
    assert item.affixes == expected_affixes


def test_item_class_to_tag_mapping():
    assert item_class_to_tag("Body Armours") == "body_armour"
    assert item_class_to_tag("Gloves") == "gloves"
    assert item_class_to_tag("Wands") == "wand"
    assert item_class_to_tag("Quarterstaves") == "warstaff"
    assert item_class_to_tag("Foci") == "focus"
    assert item_class_to_tag("One Hand Swords") == "sword"
    assert item_class_to_tag("Two Hand Swords") == "sword"
    assert item_class_to_tag("Waystones") == "waystone"
    assert item_class_to_tag("Totally Unknown") is None


def test_parse_item_text_desecrated_modifier():
    raw = """Item Class: Helmets
Rarity: Rare
Hate Veil
Sorcerous Tiara
--------
Quality: +20% (augmented)
Energy Shield: 454 (augmented)
--------
Requires: Level 70, 99 Int
--------
Sockets: S S 
--------
Item Level: 82
--------
36% increased Armour, Evasion and Energy Shield (rune)
--------
{ Fractured Prefix Modifier "Dazzling" (Tier: 1) — Energy Shield }
+64(61-73) to maximum Energy Shield
{ Prefix Modifier "Unassailable" (Tier: 1) — Energy Shield }
99(92-100)% increased Energy Shield
{ Desecrated Prefix Modifier "Athlete's" (Tier: 2) — Life }
+140(120-149) to maximum Life
--------
Fractured Item
"""
    item = parse_item_text(raw)
    assert item.item_class == "Helmets"
    assert item.item_level == 82
    assert item.rarity == "Rare"
    assert item.affixes == (
        "99(92-100)% increased Energy Shield",
        "+140(120-149) to maximum Life",
    )
    assert item.fractured_affixes == ("+64(61-73) to maximum Energy Shield",)


def test_is_defence_compatible():
    es_item = frozenset({"int"})
    hybrid = frozenset({"str", "dex"})
    assert is_defence_compatible(es_item, ["str_armour"]) is False
    assert is_defence_compatible(es_item, ["int_armour"]) is True
    assert is_defence_compatible(hybrid, ["str_armour"]) is True
    assert is_defence_compatible(hybrid, ["str_dex_armour"]) is True
    assert is_defence_compatible(hybrid, ["int_armour"]) is False
    assert is_defence_compatible(es_item, []) is True
    assert is_defence_compatible(frozenset(), ["str_armour"]) is True


def test_parse_item_text_corrupted_not_appended_to_last_affix():
    raw = """Item Class: Body Armours
Rarity: Rare
Corrupted Plate
--------
Item Level: 80
--------
{ Prefix Modifier "Sanguine" (Tier: 1) - Life }
+90(85-99) to maximum Mana
{ Suffix Modifier "of the Crusade" (Tier: 1) - Critical }
+20(19-21)% to Critical Damage Bonus
Corrupted
"""
    item = parse_item_text(raw)
    assert item.rarity == "Rare"
    assert item.affixes == (
        "+90(85-99) to maximum Mana",
        "+20(19-21)% to Critical Damage Bonus",
    )
    assert not any("Corrupted" in a for a in item.affixes)


def test_parse_item_text_mirrored_not_appended_to_last_affix():
    raw = """Item Class: Amulets
Rarity: Rare
Mirrored Charm
--------
Item Level: 79
--------
{ Prefix Modifier "Sanguine" (Tier: 1) - Life }
+10 to maximum Life
Mirrored
"""
    item = parse_item_text(raw)
    assert item.affixes == ("+10 to maximum Life",)
    assert not any("Mirrored" in a for a in item.affixes)


def test_parse_item_text_magic_with_only_fractured_mod():
    raw = """Item Class: Gloves
Rarity: Magic
Grip
--------
Item Level: 20
--------
{ Fractured Prefix Modifier "Athlete's" (Tier: 2) - Life }
+10 to maximum Life
--------
Fractured Item
"""
    item = parse_item_text(raw)
    assert item.rarity == "Magic"
    assert item.affixes == ()
    assert item.fractured_affixes == ("+10 to maximum Life",)
