import functools
import logging
import time
from dataclasses import dataclass
from pathlib import Path

from PIL import Image, UnidentifiedImageError
from pytesseract import TesseractError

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


@dataclass
class Result:
    file: str
    status: str
    text: str = ""
    confidence: float = 0.0
    stats: TextStats | None = None
    error: str = ""
    t_preprocess: float = 0.0
    t_ocr: float = 0.0
    t_analysis: float = 0.0
    t_total: float = 0.0

    def to_row(self):
        return {
            "file": self.file,
            "status": self.status,
            "words": self.stats.word_count if self.stats else 0,
            "language": self.stats.language if self.stats else "",
            "confidence": round(self.confidence, 1),
            "t_preprocess": round(self.t_preprocess, 4),
            "t_ocr": round(self.t_ocr, 4),
            "t_analysis": round(self.t_analysis, 4),
            "t_total": round(self.t_total, 4),
            "error": self.error,
        }


class Pipeline:
    def __init__(self, steps=("gray",), lang=LANG, psm=3, top_n=5):
        self.steps = list(steps)
        self.lang = lang
        self.psm = psm
        self.analyzer = TextAnalyzer(top_n=top_n)

    @timed
    def _preprocess(self, path):
        image = Image.open(path)
        image.load()
        return preprocess(image, self.steps)

    @timed
    def _ocr(self, image):
        text = ocr_image(image, lang=self.lang, psm=self.psm)
        conf = mean_confidence(image, lang=self.lang, psm=self.psm)
        return text, conf

    @timed
    def _analyze(self, text):
        return self.analyzer.analyze(text)

    def process(self, path):
        path = Path(path)
        start = time.perf_counter()
        try:
            image, t_pre = self._preprocess(path)
            (text, conf), t_ocr = self._ocr(image)
            stats, t_an = self._analyze(text)
        except (FileNotFoundError, TesseractError, UnidentifiedImageError) as e:
            logger.error("%s: %s", path.name, e)
            return Result(
                file=path.name,
                status="error",
                error=f"{type(e).__name__}: {e}",
                t_total=time.perf_counter() - start,
            )

        status = "ok" if stats.word_count > 0 else "empty"
        if status == "empty":
            logger.warning("%s: no text recognised", path.name)
        else:
            logger.info("%s: %d words, conf %.1f", path.name, stats.word_count, conf)
        return Result(
            file=path.name,
            status=status,
            text=text.strip(),
            confidence=conf,
            stats=stats,
            t_preprocess=t_pre,
            t_ocr=t_ocr,
            t_analysis=t_an,
            t_total=time.perf_counter() - start,
        )


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    from ocr import SAMPLES_DIR

    pipeline = Pipeline(steps=["gray"])
    for name in ["ua_screen.png", "photo.jpg", "nope.png"]:
        r = pipeline.process(SAMPLES_DIR / name)
        print(r.status, r.stats.word_count if r.stats else "-", round(r.confidence, 1), r.error)
