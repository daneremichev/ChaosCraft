import ctypes
import logging
import random
import time
from ctypes import wintypes

import pydirectinput

pydirectinput.PAUSE = 0.005
pydirectinput.FAILSAFE = True

logger = logging.getLogger(__name__)

class InputController:
    def __init__(self) -> None:
        pydirectinput.PAUSE = 0.005

    def click_random_in(self, region: tuple[int, int, int, int]) -> None:
        self.left_click_random_in(region)

    def left_click_random_in(self, region: tuple[int, int, int, int]) -> None:
        self._click_at(region, "left")

    def right_click_random_in(self, region: tuple[int, int, int, int]) -> None:
        self._click_at(region, "right")

    def hover_random_in(self, region: tuple[int, int, int, int]) -> None:
        """Moves the cursor into the region without clicking (to show a tooltip)."""
        x, y, width, height = region
        target_x = x + random.randint(0, width - 1)
        target_y = y + random.randint(0, height - 1)
        self._move_to_smoothly(target_x, target_y)

    def _move_to_smoothly(self, target_x: int, target_y: int) -> None:
        """Плавно перемещает курсор к цели по кривой Безье с рандомной дугой и easing."""
        point = wintypes.POINT()
        ctypes.windll.user32.GetCursorPos(ctypes.byref(point))
        start_x, start_y = point.x, point.y

        if start_x == target_x and start_y == target_y:
            return

        dx = target_x - start_x
        dy = target_y - start_y
        dist = (dx * dx + dy * dy) ** 0.5

        # Контрольная точка смещена перпендикулярно для естественной дуги
        offset = random.uniform(-0.15, 0.15) * dist
        if dist > 0:
            perp_x = -dy / dist
            perp_y = dx / dist
        else:
            perp_x, perp_y = 0.0, 0.0

        ctrl_x = start_x + dx * 0.5 + perp_x * offset
        ctrl_y = start_y + dy * 0.5 + perp_y * offset

        # Шаги: 5–10 в зависимости от расстояния
        steps = max(5, min(10, int(dist / 40) + 5))

        for i in range(1, steps + 1):
            t = i / steps
            # Smoothstep easing: медленный старт, быстрый центр, медленный финиш
            t_eased = t * t * (3 - 2 * t)

            x = int((1 - t_eased) ** 2 * start_x + 2 * (1 - t_eased) * t_eased * ctrl_x + t_eased ** 2 * target_x)
            y = int((1 - t_eased) ** 2 * start_y + 2 * (1 - t_eased) * t_eased * ctrl_y + t_eased ** 2 * target_y)

            pydirectinput.moveTo(x, y)
            time.sleep(random.uniform(0.004, 0.010))

        # Микрокорректировка в конце (как у человека при наведении)
        jitter_x = target_x + random.randint(-1, 1)
        jitter_y = target_y + random.randint(-1, 1)
        pydirectinput.moveTo(jitter_x, jitter_y)

    def _click_at(self, region: tuple[int, int, int, int], button: str) -> None:
        x, y, width, height = region
        click_x = x + random.randint(0, width - 1)
        click_y = y + random.randint(0, height - 1)

        logger.debug("Clicking at random point: (%d, %d)", click_x, click_y)
        self._move_to_smoothly(click_x, click_y)
        pydirectinput.mouseDown(button=button)
        time.sleep(random.uniform(0.020, 0.060))
        pydirectinput.mouseUp(button=button)

    def copy_item(self) -> None:
        logger.debug("Executing copy_item (Ctrl+C) via pydirectinput")
        pydirectinput.keyDown('ctrl')
        time.sleep(random.uniform(0.005, 0.020))
        pydirectinput.keyDown('c')
        time.sleep(random.uniform(0.010, 0.040))
        pydirectinput.keyUp('c')
        pydirectinput.keyUp('ctrl')

    def is_stop_hotkey_pressed(self) -> bool:
        import keyboard as kb
        # Проверяем, зажата ли клавиша остановки F9
        return bool(kb.is_pressed("f9"))

    def press_shift(self) -> None:
        logger.debug("Pressing Shift")
        pydirectinput.keyDown('shift')

    def release_shift(self) -> None:
        logger.debug("Releasing Shift")
        pydirectinput.keyUp('shift')