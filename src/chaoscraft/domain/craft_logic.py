import logging
import re

from chaoscraft.domain.models import Item, StopReason

logger = logging.getLogger(__name__)


def _normalize_affix_text(text: str) -> str:
    """Normalizes an affix string for comparison.

    RePoE template text uses '(min-max)' value ranges and '[key|display]' stat
    notation, while copied in-game text has concrete values (e.g. '+12 to
    Strength'). Normalizing both sides to a canonical '+# to strength' form
    lets them match regardless of the source format.
    """
    text = text.lower()
    # '[key|display]' -> 'display'; '[key]' -> 'key'
    text = re.sub(r"\[[^\]|]*\|", "", text)
    text = text.replace("[", "").replace("]", "")
    # '(min-max)' ranges and concrete numbers -> '#'
    text = re.sub(r"\([^)]*\)", "#", text)
    text = re.sub(r"\d+(?:\.\d+)?", "#", text)
    # Collapse whitespace (multi-line affixes -> single line)
    text = re.sub(r"\s+", " ", text).strip()
    return text


def is_target_affix_present(item: Item, target_affixes: list[str]) -> bool:
    """
    Checks if any of the target affixes are present in the item's affixes.

    Both the target templates and the item affixes are normalized before
    comparing, so a target like '+(5-8) to [Strength|Strength]' matches the
    copied in-game text '+12 to Strength'.
    """
    if not target_affixes:
        return False

    normalized_affixes = [_normalize_affix_text(a) for a in item.affixes]

    for target in target_affixes:
        normalized_target = _normalize_affix_text(target)
        if not normalized_target:
            continue
        if any(normalized_target in affix for affix in normalized_affixes):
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
