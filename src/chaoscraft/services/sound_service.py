import logging
import winsound

from chaoscraft.config import get_resource_path

logger = logging.getLogger(__name__)


class SoundService:
    """Plays a success sound via the native Windows API (no QtMultimedia/FFmpeg)."""

    def play_success(self) -> None:
        try:
            path = get_resource_path("chaoscraft", "assets/success.wav")
            if not path.exists():
                logger.warning(f"Sound file not found: {path}")
                return
            winsound.PlaySound(str(path), winsound.SND_FILENAME | winsound.SND_ASYNC)
        except Exception as e:  # noqa: BLE001 — best-effort sound playback
            logger.warning(f"Failed to play success sound: {e}")
