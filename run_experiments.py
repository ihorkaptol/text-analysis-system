import csv
import os
import statistics
from pathlib import Path

from generate_dataset import DATASET_DIR
from gui_worker import run_parallel

RESULTS_DIR = Path(__file__).parent / "results"
N_VALUES = [1, 2, 4, 8, 12, 16, 20]
REPEATS = 3


def load_paths():
    with open(DATASET_DIR / "manifest.csv", encoding="utf-8") as f:
        return [DATASET_DIR / row["file"] for row in csv.DictReader(f)]


def measure(paths, n_workers):
    rows = []
    total = run_parallel(paths, n_workers, on_result=rows.append)
    ok = sum(1 for r in rows if r["status"] == "ok")
    return total, ok


if __name__ == "__main__":
    RESULTS_DIR.mkdir(exist_ok=True)
    paths = load_paths()
    n_values = [n for n in N_VALUES if n <= (os.cpu_count() or 1)]
    print(f"Requests: {len(paths)}, N: {n_values}, repeats: {REPEATS}")

    table = []
    for n in n_values:
        times = []
        for k in range(REPEATS):
            total, ok = measure(paths, n)
            times.append(total)
            print(f"N={n:>2}  run {k + 1}: {total:6.2f} s  ok {ok}/{len(paths)}")
        table.append({"N": n, "T_mean": statistics.mean(times),
                      "T_min": min(times), "T_max": max(times)})

    t1 = table[0]["T_mean"]
    for row in table:
        row["S"] = t1 / row["T_mean"]
        row["E"] = row["S"] / row["N"]

    print()
    print(f"{'N':>3} {'T, s':>8} {'S':>6} {'E':>6}")
    for row in table:
        print(f"{row['N']:>3} {row['T_mean']:8.2f} {row['S']:6.2f} {row['E']:6.2f}")

    out_path = RESULTS_DIR / "experiments.csv"
    with open(out_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(table[0]))
        writer.writeheader()
        writer.writerows(table)
    print("Saved: ", out_path)
