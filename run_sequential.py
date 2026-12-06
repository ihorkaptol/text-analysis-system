import csv
import time
from pathlib import Path

from PIL import Image

from ocr import SAMPLES_DIR
from pipeline import Pipeline, setup_logging

RESULTS_DIR = Path(__file__).parent / "results"
BAD_DIR = RESULTS_DIR / "bad_inputs"
IMAGE_SUFFIXES = {".png", ".jpg", ".jpeg"}
REPEATS = 3


def collect_images(folder):
    return sorted(p for p in folder.iterdir() if p.suffix.lower() in IMAGE_SUFFIXES)


def make_bad_inputs():
    BAD_DIR.mkdir(parents=True, exist_ok=True)
    Image.new("L", (400, 120), color=255).save(BAD_DIR / "blank.png")
    (BAD_DIR / "broken.png").write_text("this is not an image", encoding="utf-8")
    return [BAD_DIR / "blank.png", BAD_DIR / "broken.png", BAD_DIR / "missing.png"]


if __name__ == "__main__":
    RESULTS_DIR.mkdir(exist_ok=True)
    setup_logging(RESULTS_DIR / "pipeline.log")

    paths = collect_images(SAMPLES_DIR) * REPEATS
    paths += make_bad_inputs()

    pipeline = Pipeline(steps=["gray"])
    start = time.perf_counter()
    results = [pipeline.process(p) for p in paths]
    total = time.perf_counter() - start

    ok = [r for r in results if r.status == "ok"]
    n_empty = len([r for r in results if r.status == "empty"])
    n_error = len([r for r in results if r.status == "error"])
    mean_service = sum(r.t_total for r in ok) / len(ok)
    throughput = len(results) / total

    print(f"Requests: {len(results)}  ok: {len(ok)}  empty: {n_empty}  error: {n_error}")
    print(f"Total time T1: {total:.2f} s")
    print(f"Mean service time (ok): {mean_service:.3f} s")
    print(f"Throughput: {throughput:.2f} requests/s")
    slowest = max(ok, key=lambda r: r.t_total)
    print(f"Slowest: {slowest.file} ({slowest.t_total:.2f} s)")
    ocr_share = sum(r.t_ocr for r in ok) / sum(r.t_total for r in ok)
    print(f"OCR share of service time: {ocr_share:.1%}")

    out_path = RESULTS_DIR / "sequential.csv"
    with open(out_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(results[0].to_row()))
        writer.writeheader()
        writer.writerows(r.to_row() for r in results)
    print("Saved:", out_path)
