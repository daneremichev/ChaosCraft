import json
import os
import urllib.request
from collections.abc import Callable
from typing import Any

from chaoscraft.config import get_user_affix_path
from chaoscraft.domain.models import DEFENCE_COMPONENTS

# URL for the raw mods data from RePoE
MODS_URL = "https://raw.githubusercontent.com/repoe-fork/poe2/master/data/mods.json"

def convert_repow_to_internal(raw_data: dict[str, Any]) -> list[dict[str, Any]]:
    """
    Converts raw RePoE data into the internal ChaosCraft format.
    Filters for item prefixes and suffixes.
    """
    converted = []

    # Whitelist of allowed base classes
    ALLOWED_ITEM_CLASSES = {
        "ring", "amulet", "belt", "body_armour", "helmet", "gloves", 
        "boots", "shield", "focus", "quiver", "trap", "wand", "staff", 
        "sceptre", "bow", "crossbow", "sword", "axe", "mace", "spear", 
        "flail", "claw", "dagger", "warstaff", "talisman", "waystone",
        "low_tier_map"
    }

    # RePoE tags many mods with generic/hierarchical tags instead of a concrete
    # slot (e.g. a defence mod tagged 'str_armour' applies to every armour slot,
    # and '% increased Physical Damage' is tagged 'weapon'). Expand these to the
    # concrete slots they cover so they aren't dropped.
    ARMOUR_SLOTS = ("body_armour", "helmet", "gloves", "boots", "shield")
    ONE_HAND_WEAPONS = ("wand", "sceptre", "dagger", "claw", "sword", "axe", "mace", "flail")
    TWO_HAND_WEAPONS = ("staff", "warstaff", "bow", "crossbow", "spear")

    TAG_TO_SLOTS = {
        "armour": ARMOUR_SLOTS,
        "str_armour": ARMOUR_SLOTS,
        "dex_armour": ARMOUR_SLOTS,
        "int_armour": ARMOUR_SLOTS,
        "str_dex_armour": ARMOUR_SLOTS,
        "str_int_armour": ARMOUR_SLOTS,
        "dex_int_armour": ARMOUR_SLOTS,
        "str_dex_int_armour": ARMOUR_SLOTS,
        "weapon": ONE_HAND_WEAPONS + TWO_HAND_WEAPONS,
        "one_hand_weapon": ONE_HAND_WEAPONS,
        "two_hand_weapon": TWO_HAND_WEAPONS,
    }
    
    for affix_id, details in raw_data.items():
        # Filter: only explicit prefix/suffix mods (chaos-orbable). 'unique' mods
        # only appear on unique items and cannot be targeted by chaos slamming.
        domain = details.get("domain")
        gen_type = details.get("generation_type")
        
        if domain in ("item", "map", "area") and gen_type in ("prefix", "suffix"):
            # Filter essence-only mods
            if details.get("is_essence_only") is True:
                continue

            spawn_weights = details.get("spawn_weights", [])
            
            # Check if it's a corrupted mod via tags in spawn_weights or groups
            is_corrupted = any(
                "corrupted" in str(sw.get("tag", "")).lower() 
                for sw in spawn_weights
            ) or any(
                "corrupted" in str(group).lower() 
                for group in details.get("groups", [])
            )
            if is_corrupted:
                continue

            # Extract spawn tags where weight > 0
            spawn_tags = [
                sw["tag"] for sw in spawn_weights
                if sw.get("weight", 0) > 0
            ]

            # Record the defence-type tags (str_armour, int_armour, ...) so the
            # UI can filter affixes by the base's defence type.
            defence_tags = [t for t in spawn_tags if t in DEFENCE_COMPONENTS]

            # Keep direct slot tags, then expand generic/hierarchical tags
            # (e.g. 'str_armour' -> all armour slots).
            filtered_item_classes = [t for t in spawn_tags if t in ALLOWED_ITEM_CLASSES]
            for tag in spawn_tags:
                for slot in TAG_TO_SLOTS.get(tag, ()):
                    if slot not in filtered_item_classes:
                        filtered_item_classes.append(slot)

            # If domain is 'area' or 'map', ensure 'waystone' is in the list
            if domain in ("area", "map") and "waystone" not in filtered_item_classes:
                filtered_item_classes.append("waystone")

            # If no whitelisted classes are present, skip this modifier
            if not filtered_item_classes:
                continue

            # Get human-readable text or fallback to name
            text = details.get("text") or details.get("name", "")
            
            converted.append({
                "id": affix_id,
                "text": text,
                "type": gen_type,
                "item_classes": filtered_item_classes,
                "aliases": [details.get("name")] if details.get("name") else [],
                "required_level": details.get("required_level", 0),
                "defence_tags": defence_tags,
            })
            
    return converted

def update_affixes(progress_callback: Callable[[str], None] | None = None) -> int:
    """
    Downloads mods from RePoE, converts them, and saves to the user's affix path.
    Returns the number of affixes loaded.
    """
    if progress_callback:
        progress_callback("Скачивание...")

    try:
        with urllib.request.urlopen(MODS_URL, timeout=15) as response:
            raw_data = json.loads(response.read().decode('utf-8'))
    except (OSError, ValueError) as e:
        raise RuntimeError(f"Не удалось скачать базу аффиксов: {e}")

    if progress_callback:
        progress_callback("Конвертация...")
    
    affixes = convert_repow_to_internal(raw_data)

    if progress_callback:
        progress_callback("Сохранение...")

    target_path = get_user_affix_path()
    temp_path = target_path.with_suffix(".tmp")

    try:
        # Ensure directory exists
        target_path.parent.mkdir(parents=True, exist_ok=True)

        # Atomic write using a temporary file
        with open(temp_path, "w", encoding="utf-8") as f:
            json.dump({"affixes": affixes}, f, ensure_ascii=False, indent=4)
        
        os.replace(temp_path, target_path)
    except PermissionError:
        if temp_path.exists():
            temp_path.unlink()
        raise PermissionError("Нет прав на запись в папку с программой. Распакуйте ChaosCraft в папку, доступную для записи (например, на рабочий стол)")
    except OSError as e:
        if temp_path.exists():
            temp_path.unlink()
        raise RuntimeError(f"Ошибка при сохранении базы аффиксов: {e}")

    return len(affixes)
