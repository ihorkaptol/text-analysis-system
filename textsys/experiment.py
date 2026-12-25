import csv

from textsys.paths import DATASET_DIR
from textsys.worker import run_parallel


def load_paths():
    with open(DATASET_DIR / "manifest.csv", encoding="utf-8") as f:
        return [DATASET_DIR / row["file"] for row in csv.DictReader(f)]


def measure(paths, n_workers):
    rows = []
    total = run_parallel(paths, n_workers, on_result=rows.append)
    ok = sum(1 for r in rows if r["status"] == "ok")
    return total, ok