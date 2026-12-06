import logging
import math
import random
import time

logger = logging.getLogger(__name__)


def human_delay(
    min_ms: int | None = None,
    max_ms: int | None = None,
    median_ms: int = 150,
    sigma: float = 0.25,
) -> None:
    """
    Человекоподобная задержка.

    Режимы:
    - Если заданы min_ms и max_ms — используется равномерное распределение (для обратной совместимости).
    - Иначе — логнормальное распределение с медианой median_ms и сигмой sigma.
      Большинство задержек близки к медиане, но изредка бывают длинными (имитация «задумался»).

    Логнормальное распределение статистически ближе к человеческим реакциям,
    чем равномерное, и хуже детектируется античит-системами.
    """
    if min_ms is not None and max_ms is not None:
        if min_ms > max_ms:
            raise ValueError(f"min_ms ({min_ms}) cannot be greater than max_ms ({max_ms})")
        delay_ms = random.randint(min_ms, max_ms)
        logger.debug("Delay (uniform): %d ms", delay_ms)
    else:
        mu = math.log(median_ms)
        delay_ms = random.lognormvariate(mu, sigma)
        # Обрезаем экстремумы, чтобы не было пауз на 10 секунд
        delay_ms = max(50.0, min(delay_ms, 1500.0))
        logger.debug("Delay (lognormal): %.1f ms", delay_ms)

    time.sleep(delay_ms / 1000.0)