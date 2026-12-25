import csv
import os
import statistics

from textsys.experiment import load_paths, measure
from textsys.paths import RESULTS_DIR

N_VALUES = [1, 2, 4, 8, 12, 16, 20]
REPEATS = 3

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
