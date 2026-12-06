from dataclasses import dataclass
from enum import Enum

# PoE2 armour defence-type tags and their stat components: str = Armour,
# dex = Evasion, int = Energy Shield.
DEFENCE_COMPONENTS: dict[str, frozenset[str]] = {
    "str_armour": frozenset({"str"}),
    "dex_armour": frozenset({"dex"}),
    "int_armour": frozenset({"int"}),
    "str_dex_armour": frozenset({"str", "dex"}),
    "str_int_armour": frozenset({"str", "int"}),
    "dex_int_armour": frozenset({"dex", "int"}),
    "str_dex_int_armour": frozenset({"str", "dex", "int"}),
}


def is_defence_compatible(item_components: frozenset[str], affix_tags: list[str]) -> bool:
    """True if an affix with the given defence tags can roll on the item.

    An affix without defence tags is generic (applies to any armour). Otherwise
    at least one of its tags must be a subset of the item's defence components
    (e.g. a str/dex hybrid item accepts str, dex, and str_dex affixes).
    """
    if not affix_tags:
        return True
    if not item_components:
        return True
    return any(
        DEFENCE_COMPONENTS.get(tag, frozenset()) <= item_components
        for tag in affix_tags
    )


@dataclass(frozen=True)
class Item:
    name: str
    base_type: str
    rarity: str
    affixes: tuple[str, ...]
    fractured_affixes: tuple[str, ...] = ()
    item_class: str = ""
    item_level: int | None = None
    defence_components: frozenset[str] = frozenset()


class StopReason(Enum):
    TARGET_FOUND = "target_found"
    OUT_OF_CURRENCY = "out_of_currency"
    USER_STOPPED = "user_stopped"
    ERROR = "error"


@dataclass
class CraftResult:
    reason: StopReason
    attempts: int
    currency_spent: int
    elapsed_seconds: float
    target_was_fractured: bool = False
    final_item: Item | None = None
