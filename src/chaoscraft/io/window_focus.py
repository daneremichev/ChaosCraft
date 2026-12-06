import logging
import psutil
import win32gui
import win32process
import win32con
from typing import Optional

logger = logging.getLogger(__name__)

# Известные имена процессов Path of Exile 2:
# - Steam-клиент: PathOfExileSteam.exe
# - standalone-клиент (скачанный с официального сайта): PathOfExile.exe
GAME_PROCESS_NAMES = ("PathOfExileSteam.exe", "PathOfExile.exe")


def focus_game_window(process_name: str) -> Optional[int]:
    """Фокусирует окно игры по имени процесса.

    Пробует переданное имя, затем известные имена PoE2 (Steam / standalone),
    чтобы поддержать клиент, скачанный с официального сайта.
    """
    candidates: list[str] = [process_name] if process_name else []
    for name in GAME_PROCESS_NAMES:
        if name not in candidates:
            candidates.append(name)

    for name in candidates:
        hwnd = _find_visible_window(name)
        if hwnd is None:
            logger.debug("Game process '%s' not found, trying next candidate.", name)
            continue
        _focus_window(hwnd, name)
        return hwnd

    logger.warning("Game process not found. Tried: %s", ", ".join(candidates))
    return None


def _find_visible_window(process_name: str) -> Optional[int]:
    try:
        pids = [
            p.info['pid']
            for p in psutil.process_iter(['pid', 'name'])
            if p.info['name'] == process_name
        ]
    except (psutil.NoSuchProcess, psutil.AccessDenied) as e:
        logger.error("Error accessing process '%s': %s", process_name, e)
        return None

    if not pids:
        return None

    target_pid = pids[0]
    hwnd = None

    def callback(handle, extra):
        nonlocal hwnd
        # GetWindowThreadProcessId returns (thread_id, process_id)
        _, pid = win32process.GetWindowThreadProcessId(handle)
        if pid != target_pid:
            return True
        if not win32gui.IsWindowVisible(handle):
            return True
        if not win32gui.GetWindowText(handle):
            return True
        hwnd = handle
        return False  # остановить перечисление

    try:
        win32gui.EnumWindows(callback, None)
    except Exception as e:
        # EnumWindows может выбросить исключение, когда колбэк вернул False.
        # Это не ошибка, если hwnd уже найден.
        if hwnd is None:
            logger.error("EnumWindows failed: %s", e)
            return None

    if hwnd is None:
        logger.warning(
            "Visible window for process '%s' (PID %d) not found.",
            process_name, target_pid
        )
    return hwnd


def _focus_window(hwnd: int, process_name: str) -> None:
    if win32gui.IsIconic(hwnd):
        win32gui.ShowWindow(hwnd, win32con.SW_RESTORE)

    try:
        win32gui.SetForegroundWindow(hwnd)
    except Exception:
        foreground = win32gui.GetForegroundWindow()
        fg_thread, _ = win32process.GetWindowThreadProcessId(foreground)
        target_thread, _ = win32process.GetWindowThreadProcessId(hwnd)
        try:
            win32process.AttachThreadInput(fg_thread, target_thread, True)
            win32gui.BringWindowToTop(hwnd)
            win32gui.SetForegroundWindow(hwnd)
        finally:
            win32process.AttachThreadInput(fg_thread, target_thread, False)

    logger.info("Focused game window: %s (hwnd=%s)", process_name, hwnd)


def is_window_focused(hwnd: int) -> bool:
    return win32gui.GetForegroundWindow() == hwnd
