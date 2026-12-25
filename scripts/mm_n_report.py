import math

from textsys.queueing import characteristics, load

IMAGES = 48
MEASURED = {1: 10.84, 2: 5.65, 4: 3.09, 8: 2.28, 12: 2.12, 16: 2.21, 20: 2.38}
N_VALUES = [1, 2, 4, 8, 12]
LAM = 3.5


def explain(lam, mu, n):
    """Print every intermediate value for section 3 of the note."""
    rho = load(lam, mu, n)
    a = n * rho
    print(f"lambda = {lam} 1/s, mu = {mu:.4f} 1/s, N = {n}")
    print(f"rho = {lam} / ({n} * {mu:.4f}) = {rho:.4f}, N*rho = {a:.4f}")
    for k in range(n):
        print(f"  (N*rho)^{k}/{k}! = {a ** k / math.factorial(k):.4f}")
    last = a ** n / (math.factorial(n) * (1 - rho))
    print(f"  (N*rho)^{n}/({n}!*(1-rho)) = {last:.4f}")
    for key, value in characteristics(lam, mu, n).items():
        if key != "N":
            print(f"{key:>4} = {value:.4f}")


if __name__ == "__main__":
    theta = MEASURED[1] / IMAGES
    mu = 1 / theta
    print(f"theta = {MEASURED[1]} / {IMAGES} = {theta:.4f} s, mu = {mu:.3f} 1/s")
    print()
    print(f"lambda = {LAM} 1/s")
    print(f"{'N':>3} {'rho':>7} {'P0':>7} {'L':>8} {'w, s':>8} {'U, s':>7} {'m':>7}")
    for n in N_VALUES:
        r = characteristics(LAM, mu, n)
        print(f"{n:>3} {r['rho']:7.4f} {r['P0']:7.4f} {r['L']:8.5f} {r['w']:8.5f} {r['U']:7.4f} {r['m']:7.4f}")
    print()
    print(f"{'N':>3} {'X_max = N*mu':>13} {'X_meas':>8} {'X_meas/X_max':>13}")
    for n in N_VALUES:
        x_meas = IMAGES / MEASURED[n]
        print(f"{n:>3} {n * mu:13.2f} {x_meas:8.2f} {x_meas / (n * mu):13.2f}")
    print()
    print("rho = 0.8, mu_eff = X_meas / N")
    print(f"{'N':>3} {'mu_eff':>7} {'theta':>6} {'lambda':>7} {'L':>6} {'w, s':>7} {'U, s':>7} {'m':>7}")
    for n in N_VALUES:
        mu_eff = IMAGES / MEASURED[n] / n
        lam = 0.8 * n * mu_eff
        r = characteristics(lam, mu_eff, n)
        print(
            f"{n:>3} {mu_eff:7.3f} {1 / mu_eff:6.3f} {lam:7.2f} {r['L']:6.3f} {r['w']:7.4f} {r['U']:7.4f} {r['m']:7.3f}")
    print()
    explain(LAM, mu, 2)
