import logging
import re

from chaoscraft.domain.models import Item, StopReason

logger = logging.getLogger(__name__)


def _normalize_affix_text(text: str) -> str:
    """Normalizes an affix string to a structural template for comparison.

    RePoE template text uses '(min-max)' ranges and '[key|display]' notation,
    while copied in-game text carries a concrete roll plus the tier range, e.g.
    '17(15-18)% increased Armour'. Both normalize to '#% increased armour'.
    """
    text = text.lower()
    # '[key|display]' -> 'display'; '[key]' -> 'key'
    text = re.sub(r"\[[^\]|]*\|", "", text)
    text = text.replace("[", "").replace("]", "")
    # In-game 'value(range)' -> '#'
    text = re.sub(r"\d+(?:\.\d+)?\(\d+(?:\.\d+)?-\d+(?:\.\d+)?\)", "#", text)
    # Bare '(min-max)' ranges -> '#'
    text = re.sub(r"\(\d+(?:\.\d+)?-\d+(?:\.\d+)?\)", "#", text)
    # Remaining concrete numbers -> '#'
    text = re.sub(r"\d+(?:\.\d+)?", "#", text)
    # Collapse whitespace (multi-line affixes -> single line)
    text = re.sub(r"\s+", " ", text).strip()
    return text


def _extract_ranges(text: str) -> list[str]:
    """Extracts tier ranges like '(15-18)' in the order they appear."""
    return re.findall(r"\(\d+(?:\.\d+)?-\d+(?:\.\d+)?\)", text)


def is_target_affix_present(item: Item, target_affixes: list[str]) -> bool:
    """
    Checks if any of the target affixes are present in the item's affixes.

    Matches on the affix structure (stat name) and, when the target carries a
    tier range, requires the item's range to match exactly — so a target like
    '(15-18)% increased Armour' stops only on that tier, not on any roll.
    """
    if not target_affixes:
        return False

    normalized_affixes = [_normalize_affix_text(a) for a in item.affixes]

    for target in target_affixes:
        normalized_target = _normalize_affix_text(target)
        target_ranges = _extract_ranges(target)
        if not normalized_target:
            continue

        for affix, normalized_affix in zip(item.affixes, normalized_affixes):
            if normalized_target not in normalized_affix:
                continue
            if not target_ranges:
                # No tier range in the target -> a structural match is enough.
                return True
            affix_ranges = _extract_ranges(affix)
            if affix_ranges[:len(target_ranges)] == target_ranges:
                return True

    return False


def decide_stop(item: Item, target_affixes: list[str], currency_left: int, user_requested_stop: bool) -> StopReason | None:
    """
    Determines whether to stop the crafting process based on priority rules.
    """
    if user_requested_stop:
        return StopReason.USER_STOPPED

    if currency_left <= 0:
        return StopReason.OUT_OF_CURRENCY

    if is_target_affix_present(item, target_affixes):
        return StopReason.TARGET_FOUND

    return None
