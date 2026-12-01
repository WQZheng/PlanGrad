"""Predictor network used in the paper (model definition only, no training code).

A GRU encoder over kinematic features followed by a K-component Gaussian-mixture
head.  Inputs are neighbour positions in units of 100 m, relative to the current
position, over a 25-step history at 0.2 s.  The head returns, for each future
step k and mode m, a mixture weight alpha[k, m], a mean position mu[k, m, :] and
a log standard deviation log_sigma[k, m, :].
"""
from __future__ import annotations
import torch
import torch.nn as nn

SCALE = 100.0  # positions are expressed in units of 100 m


def add_kinematic_features(hist: torch.Tensor) -> torch.Tensor:
    """Append finite-difference velocity to positions: [B,L,3] -> [B,L,6]."""
    vel = torch.zeros_like(hist)
    vel[:, 1:, :] = hist[:, 1:, :] - hist[:, :-1, :]
    return torch.cat([hist, vel], dim=-1)


class GMMTrajectoryPredictor(nn.Module):
    def __init__(self, in_dim: int = 6, hidden: int = 128, T: int = 30,
                 K: int = 5, n_layers: int = 2, out_dim: int = 3):
        super().__init__()
        self.T = T
        self.K = K
        self.out_dim = out_dim
        self.encoder = nn.GRU(in_dim, hidden, num_layers=n_layers,
                              batch_first=True)
        self.ctx = nn.Sequential(
            nn.Linear(hidden, hidden), nn.ReLU(),
            nn.Linear(hidden, hidden), nn.ReLU(),
        )
        self.head_alpha = nn.Linear(hidden, T * K)
        self.head_mu = nn.Linear(hidden, T * K * out_dim)
        self.head_logsig = nn.Linear(hidden, T * K * out_dim)
        self.logsig_min, self.logsig_max = -6.0, 3.0

    def forward(self, hist_pos: torch.Tensor):
        B = hist_pos.shape[0]
        feats = add_kinematic_features(hist_pos)
        _, h = self.encoder(feats)
        z = self.ctx(h[-1])
        alpha = torch.softmax(self.head_alpha(z).view(B, self.T, self.K), dim=-1)
        mu = self.head_mu(z).view(B, self.T, self.K, self.out_dim)
        log_sigma = torch.clamp(
            self.head_logsig(z).view(B, self.T, self.K, self.out_dim),
            self.logsig_min, self.logsig_max)
        return {"alpha": alpha, "mu": mu, "log_sigma": log_sigma}
