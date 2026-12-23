# sizing scripts — FoM optimisation (ngspice) for the EE 632 op amp

From the 11-Nov-2026 run. Keep the folder layout: scripts find `gen250_tt.mod` via `../gen250_tt.mod`.

## Contents
| File | Role |
|---|---|
| `gen250_tt.mod` | ngspice model: NMOS25/PMOS25 TT from Generic_250nm.lib (LEVEL 49→8). |
| `extract_model.py` | Rebuilds `gen250_tt.mod` from the lib (verified byte-identical). |
| `opt2/ev.py` | Evaluator. `eval_fig2` (Mn5 bisection, OP, AC, ICMR OPs, 2 mV transient, DC sweep), `eval_sr` (buffer), `full_eval` (all checks + Mn5 re-centring), `GUARD`, `WMIN`. |
| `opt2/stageA.py` | 4000-design Sobol screen (seed 632) → `stageA.json`. |
| `opt2/stageBC.py` | Stage B full checks (+ seeds) → `stageB.json`; Stage C coordinate search → `stageC.json`. |
| `opt2/stageC2.py` | Remaining budget: pairwise + random moves from `stageC.json` best → `stageC2.json`. |
| `opt2/stageD.py` | Rounds `stageC2.json` best, re-verifies with Mn5 fixed, ±2% sensitivity → `stageD.json`. |
| `opt2/*.json` | Results of the 11-Nov run. JSON entries are `[design, result]`. |
| `opt/opamp.py` | Older evaluator used for per-device OP tables (`op(d, vdc)`, d includes W7). No OMP fix inside — run with `OMP_WAIT_POLICY=PASSIVE` exported. |
| `opt/lg_stage2.json` | Earlier low-gain designs (0.5 µm floor), used as Stage B seeds. |

## Setup in a fresh Linux container
```
apt-get install -y ngspice        # tested with the distro ngspice (BSIM3v3.3 = level 8)
pip install numpy scipy           # scipy only for stageA (Sobol)
cd sizing_scripts/opt2
python3 ev.py                     # self-test on Design A
```
Units in design dicts: Ib µA, widths µm, Cc pF. Keys: Ib, W8 (Mn4), W5 (Mn3), W1 (Mn1=Mn2), W3 (Mp1=Mp2), W6 (Mp3), Cc; W7 (Mn5) is solved.
