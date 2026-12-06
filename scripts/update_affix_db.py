import json
import logging
import os
import sys
import urllib.request
from pathlib import Path

# Add project root to sys.path to allow importing from src
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from src.chaoscraft.data.updater import convert_repow_to_internal

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(levelname)s: %(message)s')
logger = logging.getLogger(__name__)

def download_file(url: str, output_path: Path) -> None:
    """Downloads a file from a URL and saves it to the specified path."""
    try:
        # Ensure the parent directory exists
        output_path.parent.mkdir(parents=True, exist_ok=True)
        
        logger.info(f"Downloading {url} ...")
        urllib.request.urlretrieve(url, output_path)
        logger.info(f"Successfully downloaded to {output_path}")
    except Exception as e:
        logger.error(f"Failed to download file from {url}. Error: {e}")
        raise

if __name__ == "__main__":
    TARGET_URL = "https://raw.githubusercontent.com/repoe-fork/poe2/master/data/mods.json"
    # Using Path relative to the project root (assuming script is run from root)
    SAVE_PATH = Path("src/chaoscraft/data/affixes/poe2_current.json")

    try:
        download_file(TARGET_URL, SAVE_PATH)
        print("Download successful!")
        
        # Conversion step
        logger.info("Starting conversion to internal format...")
        with open(SAVE_PATH, 'r') as f:
            raw_data = json.load(f)
        
        converted_list = convert_repow_to_internal(raw_data)
        
        # Wrap in a dictionary to match the expected loader format: {"affixes": [...]}
        wrapped_data = {"affixes": converted_list}
        
        # Overwrite with wrapped data
        with open(SAVE_PATH, 'w') as f:
            json.dump(wrapped_data, f, indent=2)
            
        logger.info(f"Conversion complete! Saved {len(converted_list)} affixes to {SAVE_PATH}")
        print("Update successful!")
        
    except Exception:
        print("An error occurred during the update process.")
        raise
