import logging
import re

from chaoscraft.domain.models import Item, StopReason

logger = logging.getLogger(__name__)


def is_target_affix_present(item: Item, target_affixes: list[str]) -> bool:
    """
    Checks if any of the target affixes are present in the item's affixes.
    Removes tier ranges in parentheses before searching.
    """
    if not target_affixes:
        return False

    for target in target_affixes:
        target_lower = target.lower()
        if not target_lower:
            continue
        for affix in item.affixes:
            # Remove content in parentheses, e.g., "+12(10-14) to maximum Mana" -> "+12 to maximum Mana"
            cleaned_affix = re.sub(r"\(.*?\)", "", affix).lower()

            if target_lower in cleaned_affix:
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
