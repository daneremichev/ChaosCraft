import json
import logging
from pathlib import Path
from typing import Any

from chaoscraft.config import get_resource_path, get_user_affix_path

logger = logging.getLogger(__name__)

def load_affixes(path: Path | None = None) -> list[dict[str, Any]]:
    """Loads affixes from a JSON file with fallback logic."""
    if path is not None:
        target_path = path
    else:
        user_path = get_user_affix_path()
        resource_current = get_resource_path("chaoscraft.data.affixes", "poe2_current.json")
        resource_sample = get_resource_path("chaoscraft.data.affixes", "poe2_sample.json")

        if user_path.exists():
            logger.info(f"Loading affixes from user path: {user_path}")
            target_path = user_path
        elif resource_current.exists():
            logger.info(f"Using bundled poe2_current.json: {resource_current}")
            target_path = resource_current
        elif resource_sample.exists():
            logger.info(f"Using fallback poe2_sample.json: {resource_sample}")
            target_path = resource_sample
        else:
            raise FileNotFoundError("Could not find any affix database (user, bundled, or sample).")

    try:
        with open(target_path, "r", encoding="utf-8") as f:
            data = json.load(f)
        
        affixes = data.get("affixes", [])
        for affix in affixes:
            if not all(k in affix for k in ("id", "text", "type")):
                raise ValueError(f"Invalid affix format: {affix}")
        
        logger.info(f"Successfully loaded {len(affixes)} affixes from {target_path}")
        return affixes # type: ignore
    except Exception as e:
        logger.error(f"Failed to load affixes from {target_path}: {e}")
        raise
