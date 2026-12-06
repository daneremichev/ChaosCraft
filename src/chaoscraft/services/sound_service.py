import logging

from PySide6.QtCore import QUrl
from PySide6.QtMultimedia import QAudioOutput, QMediaPlayer

from chaoscraft.config import get_resource_path

logger = logging.getLogger(__name__)

class SoundService:
    def __init__(self) -> None:
        self.player = QMediaPlayer()
        self.audio_output = QAudioOutput()
        self.player.setAudioOutput(self.audio_output)

    def play_success(self) -> None:
        try:
            # Используем "chaoscraft" как пакет для доступа к assets/success.mp3
            path = get_resource_path("chaoscraft", "assets/success.mp3")
            if not path.exists():
                logger.warning(f"Sound file not found: {path}")
                return

            self.player.setSource(QUrl.fromLocalFile(str(path)))
            self.audio_output.setVolume(1.0)
            self.player.play()
        except Exception as e:  # noqa: BLE001 — best-effort sound playback
            logger.warning(f"Failed to play success sound: {e}")
