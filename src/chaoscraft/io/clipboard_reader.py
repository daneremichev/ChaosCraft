import logging
import threading
import time

import pywintypes
import win32clipboard
import win32con

logger = logging.getLogger(__name__)

class ClipboardReader:
    def __init__(self, timeout_s: float = 2.5) -> None:
        self.timeout_s = timeout_s

    def clear_clipboard(self) -> None:
        """Очищает буфер обмена."""
        win32clipboard.OpenClipboard()
        try:
            win32clipboard.EmptyClipboard()
        finally:
            win32clipboard.CloseClipboard()

    def get_clipboard_text(self, max_attempts: int = 5, delay: float = 0.02) -> str:
        """Получает текст из буфера обмена с ретраями и fallback на CF_TEXT."""
        for _ in range(max_attempts):
            try:
                win32clipboard.OpenClipboard()
            except pywintypes.error:
                time.sleep(delay)
                continue
            try:
                # Основной путь — Unicode
                if win32clipboard.IsClipboardFormatAvailable(win32con.CF_UNICODETEXT):
                    data = win32clipboard.GetClipboardData(win32con.CF_UNICODETEXT)
                    return data if data else ""

                # Fallback — ANSI
                if win32clipboard.IsClipboardFormatAvailable(win32con.CF_TEXT):
                    data = win32clipboard.GetClipboardData(win32con.CF_TEXT)
                    if isinstance(data, bytes):
                        return data.decode("cp1251", errors="replace")
                    return data if data else ""

                # Диагностика: покажем, какие форматы вообще есть
                formats = []
                fmt = win32clipboard.EnumClipboardFormats(0)
                while fmt:
                    formats.append(fmt)
                    fmt = win32clipboard.EnumClipboardFormats(fmt)
                logger.warning(f"Clipboard has no text format. Formats: {formats}")
                return ""
            except pywintypes.error as e:
                logger.warning(f"Clipboard read failed: {e}")
                time.sleep(delay)
            finally:
                try:
                    win32clipboard.CloseClipboard()
                except pywintypes.error:
                    pass
        return ""

    def read_item_text(self, timeout_s: float | None = None) -> str:
        """
        Читает текст из буфера обмена с жестким таймаутом.
        """
        timeout = timeout_s if timeout_s is not None else self.timeout_s
        
        # Since we are moving to win32clipboard and the user wants polling, 
        # we can keep this as a fallback or a wrapper.
        # To maintain compatibility with the existing threading logic for this method:
        result = []
        error = []

        def _worker() -> None:
            try:
                text = self.get_clipboard_text()
                result.append(text)
            except Exception as e:  # noqa: BLE001 — worker-thread safety net
                error.append(e)

        t = threading.Thread(target=_worker, daemon=True)
        t.start()
        t.join(timeout)

        if t.is_alive():
            raise TimeoutError(f"Clipboard did not update within {timeout} seconds (thread hung).")

        if error:
            raise error[0]

        if result and result[0]:
            return str(result[0]).strip()

        raise TimeoutError(f"Clipboard did not update within {timeout} seconds (empty).")
