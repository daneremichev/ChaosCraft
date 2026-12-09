import logging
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
        """Polls the clipboard until non-empty item text appears, or raises TimeoutError."""
        timeout = timeout_s if timeout_s is not None else self.timeout_s
        deadline = time.monotonic() + timeout
        while True:
            text = self.get_clipboard_text()
            if text:
                return text.strip()
            if time.monotonic() >= deadline:
                raise TimeoutError(f"Clipboard did not update within {timeout} seconds (empty).")
            time.sleep(0.02)
