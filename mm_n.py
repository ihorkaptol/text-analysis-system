import math


def load(lam, mu, n):
    """rho: load of one processor."""
    rho = lam / (n * mu)
    return rho


def p0(lam, mu, n):
    """p0: probability that the system is empty."""
    rho = load(lam, mu, n)
    if rho >= 1:
        raise ValueError(f"rho = {rho:.3f} >= 1: the queue grows without limit")
    a = n * rho
    total = sum(a ** k / math.factorial(k) for k in range(n))
    total += a ** n / (math.factorial(n) * (1 - rho))
    return 1 / total


def queue_length(lam, mu, n):
    """L: mean number of requests waiting in the queue."""
    rho = load(lam, mu, n)
    return p0(lam, mu, n) * n ** n * rho ** (n + 1) / (math.factorial(n) * (1 - rho) ** 2)


def waiting_time(lam, mu, n):
    """w: mean waiting time in the queue, s."""
    return queue_length(lam, mu, n) / lam


def time_in_system(lam, mu, n):
    """U: mean time in the system (waiting + service), s."""
    return waiting_time(lam, mu, n) + 1 / mu


def in_system(lam, mu, n):
    """m: mean number of requests in the system."""
    return queue_length(lam, mu, n) + n * load(lam, mu, n)


def characteristics(lam, mu, n):
    return {
        "N": n,
        "rho": load(lam, mu, n),
        "P0": p0(lam, mu, n),
        "L": queue_length(lam, mu, n),
        "w": waiting_time(lam, mu, n),
        "U": time_in_system(lam, mu, n),
        "m": in_system(lam, mu, n),
    }
