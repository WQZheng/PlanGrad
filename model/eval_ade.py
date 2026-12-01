"""Open-loop displacement error of the released checkpoints.

The evaluation windows are the 200 neighbour histories of the primary evaluation
set (25 steps at 0.2 s, units of 100 m, recentred at the last observed step) with
their ground-truth futures (30 steps).  ADE is the error of the mixture-mean
forecast, averaged over the 200 windows, in metres.

Usage:  python model/eval_ade.py
"""
from __future__ import annotations
import os
import sys

import numpy as np
import torch

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)

from predictor import GMMTrajectoryPredictor, SCALE  # noqa: E402

CKPT = [("stage1.pt", 20.90), ("stage1b.pt", 1.84), ("stage2.pt", 4.32)]


def main():
    data = np.load(os.path.join(ROOT, "data", "ade_eval.npz"))
    hist = torch.tensor(data["neigh_hist"], dtype=torch.float64)
    fut = torch.tensor(data["neigh_fut"], dtype=torch.float64)
    print("%-14s %8s %8s   %s" % ("checkpoint", "ADE (m)", "paper", "check"))
    bad = 0
    for name, expected in CKPT:
        path = os.path.join(ROOT, "checkpoints", name)
        if not os.path.exists(path):
            print("%-14s  missing" % name)
            bad += 1
            continue
        net = GMMTrajectoryPredictor(T=30, K=5).double()
        net.load_state_dict(torch.load(path, map_location="cpu"))
        net.eval()
        with torch.no_grad():
            out = net(hist)
            mean_pred = (out["alpha"].unsqueeze(-1) * out["mu"]).sum(2)
            ade = float(torch.linalg.norm(mean_pred - fut, dim=-1).mean()) * SCALE
        ok = abs(ade - expected) <= 0.01
        bad += 0 if ok else 1
        print("%-14s %8.2f %8.2f   %s" % (name, ade, expected, "OK" if ok else "FAIL"))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
