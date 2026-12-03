"""Numerical check of the reported fixed-order exponent eta = beta(alpha-1-r)/[r(alpha-2)].

Uses Theorem 1 (WALD_STOPPED.md) closed form, with E[T_k] replaced by its scale 1/lambda:
  cost/R = r + (r/mu_r)^beta * (Z_k/Z_alpha) * lambda^{-1} / R
mu_r = E[first r-collision time] computed exactly by Poissonization:
  mu_r = int_0^inf prod_x P(Pois(p_x t) < r) dt.
Family: H equal heads of mass a each, N tail labels sharing the rest.
For each R-bin take the max ratio over the family grid; fit log-log slope.
"""
import math, sys
import numpy as np

def log_cdf_lt(r, x):
    """log P(Pois(x) < r), vectorized, stable for small and large x."""
    x = np.asarray(x, dtype=float)
    out = np.empty_like(x)
    small = x < 1.0
    xs = x[small]
    # tail = P(Pois >= r) via series
    tail = np.zeros_like(xs)
    term = np.exp(-xs) * xs**r / math.factorial(r)
    for j in range(r, r + 40):
        tail += term
        term = term * xs / (j + 1)
    out[small] = np.log1p(-tail)
    xl = x[~small]
    s = np.zeros_like(xl)
    term = np.ones_like(xl)
    for j in range(r):
        s += term
        term = term * xl / (j + 1)
    out[~small] = -xl + np.log(s)
    return out

def mu(r, masses, counts):
    if r == 1:
        return 1.0
    pmax = max(masses)
    # integrate over u = log t
    u = np.linspace(math.log(1e-3 / pmax), math.log(200.0 * r / min(masses)), 6000)
    t = np.exp(u)
    lp = np.zeros_like(t)
    for m, c in zip(masses, counts):
        lp += c * log_cdf_lt(r, m * t)
    f = np.exp(lp + u)
    return float(np.trapezoid(f, u)) + 1e-3 / pmax  # region below grid ~ integrand 1

def Z(s, masses, counts):
    return sum(c * m**s for m, c in zip(masses, counts))

def ratio(alpha, r, masses, counts):
    k = math.floor(alpha); beta = alpha - k
    R = Z(alpha - 1, masses, counts) / Z(alpha, masses, counts)
    lam = Z(k, masses, counts) ** (1.0 / k)
    mur = mu(r, masses, counts)
    second = (r / mur) ** beta * Z(k, masses, counts) / Z(alpha, masses, counts) / lam
    return R, (r * R + second) / R

def run(alpha, r, H=1):
    rows = []
    for a in np.logspace(-6, math.log10(0.9 / H), 40):
        for logN in np.linspace(1, 14, 40):
            N = 10 ** logN
            rest = 1 - H * a
            if rest <= 0:
                continue
            masses = [a, rest / N]; counts = [H, N]
            R, q = ratio(alpha, r, masses, counts)
            rows.append((R, q))
    rows = np.array(rows)
    bins = np.logspace(1, 6, 11)
    xs, ys = [], []
    for lo, hi in zip(bins[:-1], bins[1:]):
        sel = (rows[:, 0] >= lo) & (rows[:, 0] < hi)
        if sel.sum():
            i = np.argmax(rows[sel, 1])
            xs.append(rows[sel, 0][i]); ys.append(rows[sel, 1][i])
    xs, ys = np.log(xs), np.log(ys)
    half = len(xs) // 2
    slope = np.polyfit(xs[half:], ys[half:], 1)[0]
    return slope, np.exp(ys[-1])

if __name__ == "__main__":
    print("alpha r H  fitted_slope(log maxratio vs log R, upper half)  predicted_eta  maxratio@R~1e6")
    for alpha in [2.75, 3.5, 3.75, 4.25]:
        k = math.floor(alpha); beta = alpha - k
        for r in range(1, k + 2):
            eta = beta * (alpha - 1 - r) / (r * (alpha - 2)) if r < k else 0.0
            for H in [1]:
                s, last = run(alpha, r, H)
                print(f"{alpha:4} {r} {H}  {s:+.3f}  {eta:+.3f}  {last:.3g}")
        sys.stdout.flush()
