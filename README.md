# PlanGrad — result data and verification scripts

This repository accompanies the manuscript *PlanGrad: a differentiable
prediction–planning framework for closed-loop conflict evaluation in low-altitude
corridors*. It contains the per-encounter results behind every table and the
scripts that recompute those tables from the data, so that the reported numbers
can be checked without running the simulator.

**Authors.** Qinzheng Wang, Yiming Bie, Shiwu Li, Yuhuan Lu, Xiaofeng Li.

## What is included

| Folder | Contents |
|---|---|
| `data/` | Per-encounter results for the four result tables and the definition of the evaluation set |
| `analysis/` | `stats.py` (interval and test implementations), `verify_tables.py` (recomputes all four tables), `plot_fig6b.py` (redraws Fig. 6(b)) |
| `checkpoints/` | The three predictors used in the main experiments (`stage1.pt`, `stage1b.pt`, `stage2.pt`) |
| `model/` | `predictor.py` (network definition only), `eval_ade.py` (open-loop ADE of each checkpoint) |
| `configs/` | Planner configurations and training hyper-parameters as reported in the paper |

## What is not included

The training loop, the differentiable planning layer, the closed-loop simulator
and the aircraft dynamics model are **not** part of this release. They are the
basis of ongoing work and will be released in full on **[DATE]**. Until then they
are available from the corresponding author on request for the purpose of
verification.

Everything needed to recompute the four result tables and Fig. 6(b) is included.

## Quick start

```bash
pip install -r requirements.txt
python analysis/verify_tables.py
```

The script prints one line per table row with the value in the paper, the value
recomputed from `data/`, and `OK` or `FAIL`. A successful run ends with

```
ALL TABLES REPRODUCED (0 mismatches)
```

and exits with status 0. To redraw Fig. 6(b):

```bash
python analysis/plot_fig6b.py            # writes fig6b_xtrack_split.pdf/.png
```

To check the open-loop accuracy of the released checkpoints:

```bash
python model/eval_ade.py                 # 20.90, 1.84 and 4.32 m
```

## File-to-table mapping

| Data file | Paper item | Recomputed by |
|---|---|---|
| `data/episodes_primary_200.csv` | Table 3, Fig. 6(b), the matched comparison in Section 4.4 | `verify_tables.py`, `plot_fig6b.py` |
| `data/episodes_extended_1000.csv` | Table 4 (paired equivalence analysis) | `verify_tables.py` |
| `data/episodes_weight_sensitivity.csv` | Table B.1 (coefficient sensitivity) | `verify_tables.py` |
| `data/episodes_energy.csv` | Table C.1 (mechanical energy) | `verify_tables.py` |
| `data/encounter_set.csv` | Section 4.1.1 (evaluation set) | — |
| `data/ade_eval.npz` | Open-loop ADE of the three checkpoints | `model/eval_ade.py` |

## Data dictionary

`episodes_primary_200.csv` — 200 encounters × 7 configurations (1400 rows).

| Column | Meaning |
|---|---|
| `episode_id` | Encounter index, 0–199 |
| `config` | Configuration name as used in the paper |
| `minsep_m` | Minimum separation reached in the episode, m |
| `conflict` | 1 if `minsep_m` < 30 m, else 0 |
| `effort` | Normalised control activity of Eq. (11), sum over the 20 steps |
| `ade_m` | Open-loop ADE of the predictor behind this configuration, m (constant within a configuration) |
| `leadt_s` | Mean lead time of the first conflict signal, s (constant within a configuration) |
| `xt3_m`, `dy_m`, `dz_m` | Maximum distance of the aircraft from the straight line through its initial position along its initial velocity, and its lateral and vertical components, m; reported for Stage 2 and Stage 1b only, empty elsewhere |

`episodes_extended_1000.csv` — 1000 encounters × 5 configurations (5000 rows):
`episode_id`, `config`, `minsep_m`, `conflict`. The first 200 encounters coincide
with `episodes_primary_200.csv`.

`episodes_weight_sensitivity.csv` — 200 encounters × 6 configurations (1200 rows):
`episode_id`, `config`, `minsep_m`, `conflict`, `ade_m`. The five retrained
configurations are compared with Stage 1b on the same encounters.

`episodes_energy.csv` — 200 encounters × 7 configurations (1400 rows):
`episode_id`, `config`, `dE_Jkg` (net change in specific mechanical energy,
J kg⁻¹), `WT_Jkg` (specific thrust work, J kg⁻¹), `effort`, `minsep_m`, `conflict`.

`encounter_set.csv` — one row per encounter of the extended stream:
`episode_id`, `ego_trajectory`, `ego_start_index`, `neighbour_trajectory`,
`neighbour_start_index`, `generator_seed`, `source_pool`.

## Evaluation set

The 1000 encounters are generated from the 500 held-out source trajectories of
the public GUAM dataset (trajectory indices 2500–2999), with the generator seed
12345. Each encounter recombines an ego window and a neighbour window from that
pool, with a controlled closest-approach offset drawn from 18–32 m. The ego and
neighbour trajectory indices and window start positions are listed per encounter
in `encounter_set.csv`; the GUAM trajectories themselves are not redistributed
here. The 200-encounter primary set is the first 200 encounters of this stream.

## Two known differences

1. **Mechanical-energy table.** The values in `episodes_energy.csv` come from a
   separate replay of the 200 primary encounters under the deployment
   conditions, in which the two certificate-free configurations are solved with
   the equivalent quadratic-program formulation. In that replay their conflict
   rates are 40.0 % and 52.0 %, against 41.0 % and 53.0 % in Table 3; two
   encounters lie within a fraction of a metre of the 30 m threshold. Effort
   differs from Table 3 by less than 0.5 in every row. Table 3 itself is
   reproduced exactly from `episodes_primary_200.csv`.
2. **Retrained Stage 2.** The first row of Table B.1 is an independent
   retraining with the original coefficients, which gives 11.5 % and an ADE of
   4.74 m against 11.0 % and 4.32 m for the checkpoint used in the main text.
   This difference of one encounter reflects variation between training runs.

## Statistical methods

Conflict-rate intervals for paired comparisons use the Tango (1998) score
interval at the 90 % level, which corresponds to two one-sided tests at
α = 0.05. With no discordant pairs and n = 200 it reduces to ±1.33 percentage
points. Detection is assessed with the exact McNemar test. Continuous endpoints
use 95 % paired *t* intervals. `analysis/stats.py` implements all four and is
used by `verify_tables.py`; `python analysis/verify_tables.py` also prints the
no-discordant-pair check.

## Requirements

Python ≥ 3.9 with `numpy`, `scipy` (t quantile), `matplotlib` (Fig. 6(b)) and
`torch` (checkpoint loading only). `analysis/verify_tables.py` does not need
`torch`.

## License

Code and model definition: MIT (`LICENSE`). Data files and checkpoints:
CC BY 4.0 (`DATA_LICENSE`). The GUAM source trajectories are distributed by their
original providers under their own terms and are not included here.

## Citation

Citation information will be completed upon publication.
