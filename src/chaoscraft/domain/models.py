from dataclasses import dataclass
from enum import Enum


@dataclass(frozen=True)
class Item:
    name: str
    base_type: str
    rarity: str
    affixes: tuple[str, ...]
    fractured_affixes: tuple[str, ...] = ()
    item_class: str = ""
    item_level: int | None = None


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
