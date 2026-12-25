from matplotlib.figure import Figure

from scripts.mm_n_report import MEASURED
from textsys.paths import RESULTS_DIR


def speedup(t1, tn):
    return t1 / tn


def serial_fraction(s, n):
    """Amdahl: S = 1 / (f + (1 - f) / N) -> f = (N / S - 1) / (N - 1)."""
    return (n / s - 1) / (n - 1)


def amdahl(f, n):
    return 1 / (f + (1 - f) / n)


def make_figure(f):
    ns = list(MEASURED)
    t1 = MEASURED[1]
    fig = Figure(figsize=(6, 4), layout="constrained")
    ax = fig.subplots()
    ax.plot(ns, ns, "--", color="#9aa5a1", label="ideal S = N")
    ax.plot(ns, [amdahl(f, n) for n in ns], color="#c0612b", label=f"Amdahl, f = {f:.3f}")
    ax.plot(ns, [t1 / MEASURED[n] for n in ns], "o-", color="#1f6f5c", label="measured")
    ax.set_xlabel("N, processes")
    ax.set_ylabel("Speedup S")
    ax.set_xticks(ns)
    ax.grid(alpha=0.3)
    ax.legend()
    return fig


if __name__ == "__main__":
    t1 = MEASURED[1]
    print(f"{'N':>3} {'T, s':>6} {'S':>5} {'E':>5} {'f':>6}")
    fractions = []
    for n, tn in MEASURED.items():
        if n == 1:
            continue
        s = speedup(t1, tn)
        f = serial_fraction(s, n)
        fractions.append(f)
        print(f"{n:>3} {tn:6.2f} {s:5.2f} {s / n:5.2f} {f:6.3f}")

    f_small = (fractions[0] + fractions[1]) / 2
    print(f"\nf from N = 2 and 4: {f_small:.3f}")
    print(f"{'N':>3} {'S_meas':>7} {'S_amdahl':>9} {'ideal':>6}")
    for n, tn in MEASURED.items():
        print(f"{n:>3} {t1 / tn:7.2f} {amdahl(f_small, n):9.2f} {n:>6}")
    print(f"Amdahl limit for N -> infinity: 1 / f = {1 / f_small:.1f}")

    RESULTS_DIR.mkdir(exist_ok=True)
    out_path = RESULTS_DIR / "speedup_amdahl.png"
    make_figure(f_small).savefig(out_path, dpi=150)
    print("Saved:", out_path)
