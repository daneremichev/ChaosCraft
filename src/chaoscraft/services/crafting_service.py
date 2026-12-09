import logging
import random
import threading
import time
from typing import Any

from chaoscraft.config import Config
from chaoscraft.domain.craft_logic import decide_stop
from chaoscraft.domain.item_parser import parse_item_text
from chaoscraft.domain.models import CraftResult, StopReason
from chaoscraft.io.interval import human_delay
from chaoscraft.io.window_focus import focus_game_window, is_window_focused

logger = logging.getLogger(__name__)


class CraftingService:
    def __init__(self, config: Config, input_ctrl: Any, clipboard: Any) -> None:
        self.config = config
        self.input_ctrl = input_ctrl
        self.clipboard = clipboard
        self.stop_event = threading.Event()

    def stop(self) -> None:
        self.stop_event.set()

    def run(self) -> CraftResult:
        attempts = 0
        currency_spent = 0
        consecutive_failures = 0
        start_time = time.time()
        item = None
        reason = StopReason.USER_STOPPED
        timings = {"copy": 0.0, "read_clipboard": 0.0, "parse": 0.0, "input": 0.0, "sleep": 0.0}

        logger.info("Starting crafting service loop.")
        time.sleep(3.0) # Ожидание переключения в игру

        try:
            game_hwnd = focus_game_window(self.config.game_process_name)
            if game_hwnd is None:
                logger.error("Failed to focus game window. Aborting.")
                return CraftResult(reason=StopReason.ERROR, attempts=0, currency_spent=0, elapsed_seconds=0.0, final_item=None)

            need_setup = True
            next_micro_break = time.time() + random.uniform(10.0, 15.0)
            while not self.stop_event.is_set():
                # Проверка на хоткей остановки
                if self.input_ctrl.is_stop_hotkey_pressed(self.config.stop_hotkey):
                    logger.info("Нажата %s! Стоп.", self.config.stop_hotkey.upper())
                    self.stop_event.set()
                    break

                if not is_window_focused(game_hwnd):
                    logger.warning("Game focus lost, pausing and releasing Shift...")
                    self.input_ctrl.release_shift()
                    while not self.stop_event.is_set():
                        if is_window_focused(game_hwnd):
                            logger.info("Game focus restored. Restarting setup.")
                            need_setup = True
                            next_micro_break = time.time() + random.uniform(10.0, 15.0)
                            break
                        time.sleep(0.2)
                    if self.stop_event.is_set():
                        break
                    continue

                if need_setup:
                    t0 = time.perf_counter()
                    self.input_ctrl.press_shift()
                    timings["input"] += time.perf_counter() - t0

                    t0 = time.perf_counter()
                    human_delay(median_ms=250, sigma=0.3)
                    timings["sleep"] += time.perf_counter() - t0

                    t0 = time.perf_counter()
                    self.input_ctrl.right_click_random_in(self.config.stash_region)
                    timings["input"] += time.perf_counter() - t0

                    t0 = time.perf_counter()
                    human_delay(median_ms=350, sigma=0.3)
                    timings["sleep"] += time.perf_counter() - t0

                    need_setup = False

                if time.time() >= next_micro_break:
                    pause = random.uniform(0.5, 2.0)
                    logger.debug("Micro-break: %.2f sec", pause)
                    t0 = time.perf_counter()
                    time.sleep(pause)
                    timings["sleep"] += time.perf_counter() - t0
                    next_micro_break = time.time() + random.uniform(10.0, 15.0)

                try:
                    t0 = time.perf_counter()
                    self.input_ctrl.left_click_random_in(self.config.item_region)
                    timings["input"] += time.perf_counter() - t0

                    t0 = time.perf_counter()
                    human_delay(median_ms=200, sigma=0.25)
                    timings["sleep"] += time.perf_counter() - t0
                    
                    attempts += 1

                    # Проверка лимита орбов выполняется здесь, вне зависимости от успешности парсинга предмета
                    currency_left = (self.config.max_currency - attempts) if self.config.max_currency is not None else 9999
                    if currency_left <= 0:
                        logger.info("Лимит орбов достигнут (потрачено: %d/%d)", attempts, self.config.max_currency)
                        reason = StopReason.OUT_OF_CURRENCY
                        break

                    try:
                        t0 = time.perf_counter()
                        self.clipboard.clear_clipboard()
                        self.input_ctrl.copy_item()
                        timings["copy"] += time.perf_counter() - t0
                        
                        text = ""
                        start_poll = time.time()
                        while time.time() - start_poll < 0.10:
                            t0 = time.perf_counter() 
                            current_text = self.clipboard.get_clipboard_text()
                            timings["read_clipboard"] += time.perf_counter() - t0 
                            if current_text and current_text != text:
                                text = current_text
                                break
                            t0 = time.perf_counter()
                            time.sleep(0.005)
                            timings["sleep"] += time.perf_counter() - t0

                        if not text:
                            consecutive_failures += 1
                            logger.warning("Ctrl+C not received — item text unchanged (%d/10)", consecutive_failures)
                            if consecutive_failures >= 10:
                                logger.error("Stuck detection triggered: 10 consecutive failures. Aborting.")
                                reason = StopReason.ERROR
                                break
                            continue
                            
                        currency_spent += 1
                        
                        t0 = time.perf_counter()
                        item = parse_item_text(text)
                        timings["parse"] += time.perf_counter() - t0
                        consecutive_failures = 0
                    except Exception as e:  # noqa: BLE001 — keep the loop alive on any read/parse error
                        logger.warning(f"Ошибка чтения/парсинга: {e}")
                        continue

                    if item is not None:
                        stop_reason = decide_stop(item, self.config.target_affixes, currency_left, self.stop_event.is_set())
                        
                        if stop_reason:
                            logger.info("Stop condition met: %s", stop_reason)
                            reason = stop_reason
                            break
                except Exception:
                    logger.exception("Unexpected error during crafting loop")
                    reason = StopReason.ERROR
        finally:
            logger.debug("DEBUG: Заходим в блок finally (отпускаем Shift)...")
            try:
                t0 = time.perf_counter()
                self.input_ctrl.release_shift()
                timings["input"] += time.perf_counter() - t0
            except Exception as e:  # noqa: BLE001 — best-effort shift release
                logger.error(f"DEBUG: Ошибка при release_shift: {e}")
            logger.debug("DEBUG: Вышли из блока finally.")

        logger.debug("DEBUG: Возвращаем результат из run()")
        elapsed_seconds = time.time() - start_time
        logger.info(f"PERF: total_attempts={attempts}, {timings}")
        return CraftResult(
            reason=reason,
            attempts=attempts,
            currency_spent=currency_spent,
            elapsed_seconds=elapsed_seconds,
            final_item=item
        )
