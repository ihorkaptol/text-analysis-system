import functools
import logging
import time
from dataclasses import dataclass
from pathlib import Path

import pytesseract
from PIL import Image, UnidentifiedImageError

from ocr import LANG, mean_confidence, ocr_image
from preprocessing import preprocess
from text_analysis import TextAnalyzer, TextStats

logger = logging.getLogger(__name__)


def timed(func):
    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        start = time.perf_counter()
        result = func(*args, **kwargs)
        elapsed = time.perf_counter() - start
        logger.debug("%s took %.3f s", func.__name__, elapsed)
        return result, elapsed

    return wrapper


def setup_logging(log_path, level=logging.INFO):
    logging.basicConfig(
        level=level,
        format="%(asctime)s %(levelname)-7s %(name)s: %(message)s",
        handlers=[
            logging.StreamHandler(),
            logging.FileHandler(log_path, encoding="utf-8"),
        ],
    )


if __name__ == "__main__":
    @timed
    def slow_square(x):
        time.sleep(0.2)
        return x * x


    print(slow_square(7))
    value, seconds = slow_square(7)
    print(value, round(seconds, 1), slow_square.__name__)
