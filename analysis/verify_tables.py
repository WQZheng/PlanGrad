"""Recompute every table in the paper from the released data and compare.

Usage:  python analysis/verify_tables.py
Prints one line per table row with the published value, the value recomputed
from the CSV files in data/, and OK/FAIL.  Exit code 0 only if every row agrees.
"""
from __future__ import annotations
import csv
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "..", "data")
sys.path.insert(0, HERE)

from stats import mcnemar_exact, paired_t, tango_ci  # noqa: E402

FAIL = 0


def load(name):
    with open(os.path.join(DATA, name), newline="") as f:
        return list(csv.DictReader(f))


def group(rows):
    out = {}
    for r in rows:
        out.setdefault(r["config"], []).append(r)
    for k in out:
        out[k].sort(key=lambda r: int(r["episode_id"]))
    return out


def check(label, pub, got, tol, fmt="%.2f"):
    global FAIL
    ok = abs(pub - got) <= tol
    if not ok:
        FAIL += 1
    print("  %-34s paper %s" % (label, fmt % pub) + "   data " + (fmt % got).rjust(8)
          + "   " + ("OK" if ok else "FAIL"))


def pair(cfg_a, cfg_b, n):
    """Return (b, c, d_pp, mcnemar_p, lo_pp, hi_pp) for CR_a - CR_b."""
    ca = [int(r["conflict"]) for r in cfg_a]
    cb = [int(r["conflict"]) for r in cfg_b]
    b = sum(1 for x, y in zip(ca, cb) if x and not y)
    c = sum(1 for x, y in zip(ca, cb) if y and not x)
    lo, hi = tango_ci(b, c, n)
    return b, c, 100.0 * (sum(ca) - sum(cb)) / n, mcnemar_exact(b, c), 100 * lo, 100 * hi


# ------------------------------------------------------------------ Table 3
print("Table 3 - main comparison (200 encounters)")
prim = group(load("episodes_primary_200.csv"))
PAPER3 = {   # CR %, MinSep m, ADE m, Effort
    "Stage 2":            (11.0, 47.74, 4.32, 52.3),
    "Constant-Velocity":  (12.0, 47.80, 0.83, 52.9),
    "Vanilla-MPC":        (41.0, 29.84, 4.32, 19.1),
    "Fixed-Predictor":    (12.5, 46.34, 20.90, 51.5),
    "Soft-IPP":           (53.0, 29.06, 6.45, 17.0),
    "Conformal-MPC":      (11.5, 48.80, 20.90, 58.1),
    "Stage 1b":           (11.5, 47.79, 1.84, 52.9),
}
for name, (cr, ms, ade, ef) in PAPER3.items():
    rows = prim[name]
    n = len(rows)
    check("%s CR" % name, cr, 100.0 * sum(int(r["conflict"]) for r in rows) / n, 0.05, "%.1f")
    check("%s MinSep" % name, ms, sum(float(r["minsep_m"]) for r in rows) / n, 0.006)
    check("%s ADE" % name, ade, float(rows[0]["ade_m"]), 0.006)
    check("%s Effort" % name, ef, sum(float(r["effort"]) for r in rows) / n, 0.05, "%.1f")

# ------------------------------------------------------------------ Table 4
print("\nTable 4 - paired equivalence analysis (1000 encounters)")
ext = group(load("episodes_extended_1000.csv"))
PAPER4 = {  # (dCR, b, c, hunit p, lo, hi, dMinSep, dmin_lo, dmin_hi)
    ("Stage 2", "Stage 1b"):            (+0.1, 5, 4, 1.000, -0.45, +0.67, -0.12, -0.28, +0.03),
    ("Stage 2", "Fixed-Predictor"):      (-0.4, 5, 9, 0.424, -1.10, +0.24, +1.22, +0.87, +1.56),
    ("Stage 2", "Constant-Velocity"):    (+0.2, 6, 4, 0.754, -0.36, +0.80, -0.14, -0.28, +0.01),
    ("Stage 1b", "Fixed-Predictor"):     (-0.5, 3, 8, 0.227, -1.15, +0.05, +1.34, +1.11, +1.57),
    ("Stage 1b", "Constant-Velocity"):   (+0.1, 2, 1, 1.000, -0.27, +0.51, -0.01, -0.05, +0.03),
    ("Fixed-Predictor", "Constant-Velocity"): (+0.6, 7, 1, 0.070, +0.17, +1.20, -1.35, -1.58, -1.12),
    ("Stage 2", "Conformal-MPC"):        (+0.3, 9, 6, 0.607, -0.37, +1.01, -1.17, -1.32, -1.01),
    ("Stage 1b", "Conformal-MPC"):       (+0.2, 8, 6, 0.791, -0.45, +0.89, -1.04, -1.15, -0.93),
    ("Fixed-Predictor", "Conformal-MPC"): (+0.7, 8, 1, 0.039, +0.25, +1.33, -2.38, -2.63, -2.14),
    ("Constant-Velocity", "Conformal-MPC"): (+0.1, 7, 6, 1.000, -0.54, +0.76, -1.03, -1.13, -0.93),
}
for (a, b_), ref in PAPER4.items():
    b, c, dpp, p, lo, hi = pair(ext[a], ext[b_], 1000)
    ms_a = [float(r["minsep_m"]) for r in ext[a]]
    ms_b = [float(r["minsep_m"]) for r in ext[b_]]
    dm, dlo, dhi = paired_t(ms_a, ms_b)
    lab = "%s - %s" % (a, b_)
    check(lab + " dCR", ref[0], dpp, 0.05, "%+.1f")
    ok_bc = (b, c) == (ref[1], ref[2])
    print("  %-34s paper %d/%d   data %d/%d   %s" % (lab + " b/c", ref[1], ref[2], b, c,
                                                     "OK" if ok_bc else "FAIL"))
    globals()["FAIL"] += 0 if ok_bc else 1
    check(lab + " interval", ref[4], lo, 0.011, "%+.2f")
    check(lab + " interval", ref[5], hi, 0.011, "%+.2f")
    check(lab + " dMinSep", ref[6], dm, 0.006, "%+.2f")

# ------------------------------------------------------- Table B.1 (weights)
print("\nTable B.1 - coefficient sensitivity (200 encounters)")
ws = group(load("episodes_weight_sensitivity.csv"))
PAPERB = {
    "Original coefficients (retrained)": (11.5, 4.74, 1, 1, -1.76, +1.76),
    "Effort x0.1":                       (12.0, 5.09, 1, 2, -1.32, +2.54),
    "Separation x2":                     (12.0, 7.81, 0, 1, -0.84, +2.21),
    "No terminal displacement":          (11.5, 4.14, 1, 1, -1.76, +1.76),
    "Effort x10":                        (18.5, 16.02, 0, 14, +4.57, +10.58),
}
for name, ref in PAPERB.items():
    b, c, dpp, p, lo, hi = pair(ws[name], ws["Stage 1b"], 200)
    check("%s CR" % name, ref[0], 100.0 * sum(int(r["conflict"]) for r in ws[name]) / 200, 0.05, "%.1f")
    check("%s ADE" % name, ref[1], float(ws[name][0]["ade_m"]), 0.006)
    ok_bc = (c, b) == (ref[2], ref[3])
    print("  %-34s paper %d/%d   data %d/%d   %s" % (name + " b/c", ref[2], ref[3], c, b,
                                                     "OK" if ok_bc else "FAIL"))
    globals()["FAIL"] += 0 if ok_bc else 1
    check("%s interval" % name, ref[4], lo, 0.011, "%+.2f")
    check("%s interval" % name, ref[5], hi, 0.011, "%+.2f")

# --------------------------------------------------------- Table C.1 (energy)
print("\nTable C.1 - mechanical energy (200 encounters)")
en = group(load("episodes_energy.csv"))
PAPERC = {  # CR, dE, WT, Effort
    "Constant-Velocity": (12.0, 663, 979, 52.3),
    "Fixed-Predictor":   (12.5, 632, 957, 51.0),
    "Stage 1b":          (11.5, 665, 981, 52.5),
    "Stage 2":           (11.0, 728, 1058, 52.0),
    "Conformal-MPC":     (11.5, 765, 1085, 57.7),
    "Vanilla-MPC":       (40.0, 133, 499, 19.1),
    "Soft-IPP":          (52.0, 100, 470, 17.0),
}
for name, (cr, de, wt, ef) in PAPERC.items():
    rows = en[name]
    check("%s CR" % name, cr, 100.0 * sum(int(r["conflict"]) for r in rows) / 200, 0.05, "%.1f")
    check("%s dE" % name, de, sum(float(r["dE_Jkg"]) for r in rows) / 200, 0.5, "%.0f")
    check("%s WT" % name, wt, sum(float(r["WT_Jkg"]) for r in rows) / 200, 0.5, "%.0f")
    check("%s Effort" % name, ef, sum(float(r["effort"]) for r in rows) / 200, 0.05, "%.1f")

# --------------------------------------------------------- interval sanity check
print("\nInterval check (Tango, 90%, n = 200)")
lo, hi = tango_ci(0, 0, 200)
print("  no discordant pairs: paper -1.33 .. +1.33   data %+.2f .. %+.2f   %s"
      % (100 * lo, 100 * hi, "OK" if abs(100 * lo + 1.33) < 0.01 else "FAIL"))
globals()["FAIL"] += 0 if abs(100 * lo + 1.33) < 0.01 else 1

print("\n%s (%d mismatches)" % ("ALL TABLES REPRODUCED" if FAIL == 0 else "MISMATCHES FOUND", FAIL))
sys.exit(1 if FAIL else 0)
