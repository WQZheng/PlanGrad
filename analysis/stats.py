"""Statistical helpers used by verify_tables.py.

Implemented here so that the released data can be re-analysed without the
simulation code:

  * Wilson score interval for a single proportion;
  * exact McNemar test for paired binary outcomes;
  * Tango (1998) score interval for the difference of paired proportions
    (90% by default, i.e. two one-sided tests at alpha = 0.05);
  * paired t interval for a continuous endpoint.
"""
from __future__ import annotations
import math
from typing import Tuple

try:                      # scipy is only needed for the t quantile
    from scipy import stats as _st
except Exception:         # pragma: no cover
    _st = None


def _z(conf: float) -> float:
    if _st is not None:
        return float(_st.norm.ppf(1 - (1 - conf) / 2))
    # Acklam-free fallback for the two confidences used in the paper
    return 1.959963984540054 if abs(conf - 0.95) < 1e-9 else 1.6448536269514722


def wilson(k: int, n: int, conf: float = 0.95) -> Tuple[float, float]:
    z = _z(conf)
    p = k / n
    den = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / den
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return centre - half, centre + half


def mcnemar_exact(b: int, c: int) -> float:
    """Two-sided exact McNemar p-value from the discordant counts."""
    m = b + c
    if m == 0:
        return 1.0
    k = min(b, c)
    tail = sum(math.comb(m, i) for i in range(k + 1)) / 2 ** m
    return min(1.0, 2 * tail)


def tango_ci(b: int, c: int, n: int, conf: float = 0.90) -> Tuple[float, float]:
    """Tango (1998) score interval for p12 - p21 with matched pairs."""
    z = _z(conf)
    dhat = (b - c) / n
    if b + c == 0:
        # boundary value of the score: delta = z^2 / (n + z^2)
        half = z * z / (n + z * z)
        return -half, half

    m = n - b - c

    def zstat(d: float) -> float:
        # restricted MLE of t = p21 with p12 = t + d, by golden search
        lo = max(0.0, -d) + 1e-12
        hi = (1 - d) / 2 - 1e-12
        if hi <= lo:
            return float("nan")

        def negll(t):
            if t < -1e-12 or t + d < -1e-12 or 2 * t + d > 1 + 1e-12:
                return 1e12
            v = 0.0
            if b:
                if t + d <= 0:
                    return 1e12
                v -= b * math.log(t + d)
            if c:
                if t <= 0:
                    return 1e12
                v -= c * math.log(t)
            if m:
                s = 1 - 2 * t - d
                if s <= 0:
                    return 1e12
                v -= m * math.log(s)
            return v

        gr = (math.sqrt(5) - 1) / 2
        a, bb = lo, hi
        x1 = bb - gr * (bb - a)
        x2 = a + gr * (bb - a)
        f1, f2 = negll(x1), negll(x2)
        for _ in range(200):
            if f1 < f2:
                bb, x2, f2 = x2, x1, f1
                x1 = bb - gr * (bb - a)
                f1 = negll(x1)
            else:
                a, x1, f1 = x1, x2, f2
                x2 = a + gr * (bb - a)
                f2 = negll(x2)
        t = 0.5 * (a + bb)
        var = (2 * t + d - d * d) / n
        if not (var > 0):
            return float("nan")
        return (dhat - d) / math.sqrt(var)

    grid = [dhat + (k - 300) * 0.3 / 300 for k in range(601)]
    inside = [d for d in grid if abs(zstat(d)) <= z]
    if not inside:
        return float("nan"), float("nan")
    lo, hi = min(inside), max(inside)

    def edge(inside_pt, outside_pt):
        for _ in range(80):
            mid = 0.5 * (inside_pt + outside_pt)
            if abs(zstat(mid)) <= z:
                inside_pt = mid
            else:
                outside_pt = mid
        return inside_pt

    lo = edge(lo, lo - 0.001)
    hi = edge(hi, hi + 0.001)
    return lo, hi


def paired_t(x, y, conf: float = 0.95) -> Tuple[float, float, float]:
    """Mean of x - y with a t interval; returns (mean, lo, hi)."""
    n = len(x)
    d = [a - b for a, b in zip(x, y)]
    mean = sum(d) / n
    var = sum((v - mean) ** 2 for v in d) / (n - 1)
    se = math.sqrt(var / n)
    if _st is not None:
        q = float(_st.t.ppf(0.5 + conf / 2, n - 1))
    else:
        q = 1.96
    return mean, mean - q * se, mean + q * se
