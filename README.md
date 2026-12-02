# PlanGrad — result data and verification scripts

This repository accompanies the manuscript *Does more accurate trajectory
prediction improve separation in low-altitude aerial corridors? A closed-loop
study of prediction, planning, and manoeuvring authority*. It contains the
encounter-level results behind the result tables and a script that recomputes
those tables from the data, so that the reported numbers can be checked without
running the simulator.

**Authors.** Qinzheng Wang, Yiming Bie, Shiwu Li, Yuhuan Lu, Xiaofeng Li.

## Contents

| Folder | Contents |
|---|---|
| `data/` | Encounter-level results and the definition of the evaluation set |
| `analysis/` | `stats.py` (tests and intervals) and `verify_tables.py` (recomputes the result tables) |
| `checkpoints/` | The three predictors used in the main experiments |
| `model/` | `predictor.py` (network definition) and `eval_ade.py` (open-loop ADE of each checkpoint) |
| `configs/` | Planner configurations and training hyper-parameters |

The code for training and for the closed-loop simulation is not part of this
release. It is the basis of ongoing research and will be released in full when
that work is completed.

## Usage

```bash
pip install -r requirements.txt
python analysis/verify_tables.py     # recomputes the tables and compares them with the paper
python model/eval_ade.py             # open-loop ADE of the checkpoints (requires torch)
```

`verify_tables.py` prints the value in the paper and the value recomputed from
`data/` for every table entry and ends with `ALL TABLES REPRODUCED (0 mismatches)`.

## Data files

| File | Paper item | Rows |
|---|---|---|
| `episodes_primary_200.csv` | Table 3 | 200 encounters × 7 configurations |
| `episodes_extended_1000.csv` | Table 4 | 1000 encounters × 5 configurations |
| `episodes_weight_sensitivity.csv` | Table B.1 | 200 encounters × 6 configurations |
| `episodes_energy.csv` | Table C.1 | 200 encounters × 7 configurations |
| `encounter_set.csv` | Evaluation set (Section 4.1.1) | one row per encounter |
| `ade_eval.npz` | Evaluation windows for `eval_ade.py` | 200 windows |

Each results file has one row per encounter and configuration. `minsep_m` is the
minimum separation in metres, `conflict` is 1 if it is below 30 m, `effort` is
the control-activity measure of Eq. (11), `ade_m` is the open-loop displacement
error of the predictor in metres, and `dE_Jkg` and `WT_Jkg` are the net change
in specific mechanical energy and the specific thrust work in J kg⁻¹.

The encounters are generated from the 500 held-out source trajectories of the
public GUAM release (indices 2500–2999). `encounter_set.csv` lists the source
trajectories, window positions and generator seed of each encounter. The GUAM
trajectories themselves are not redistributed, apart from the 200 short
evaluation windows in `ade_eval.npz`.

## Notes

- `episodes_energy.csv` and `episodes_extended_1000.csv` come from a separate
  replay, whose outcomes differ slightly in numerical value from
  `episodes_primary_200.csv`. Conflict status changes only for Vanilla-MPC (two
  encounters) and Soft-IPP (four encounters), which gives 40.0 % and 52.0 % in
  Table C.1 against 41.0 % and 53.0 % in Table 3.
- The first row of Table B.1 is an independent retraining with the original
  coefficients; it differs from the main checkpoint by one encounter.
- Paired conflict-rate intervals are Tango (1998) score intervals at the 90 %
  level.

## License

Code and model definition: MIT (`LICENSE`). Data files and checkpoints:
CC BY 4.0 (`DATA_LICENSE`).

## Citation

Citation information will be completed upon publication.
