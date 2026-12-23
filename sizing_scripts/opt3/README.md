# opt3 — extended FoM sweep (11-Nov-2026, 22:06–22:45 IST, ngspice-42)

Nothing in `opt/` or `opt2/` was modified. Scripts find the model via `../gen250_tt.mod` (same as opt2).

## Rules used (design decisions, 11-Nov 22:04)
- Project.pdf fixed: L = 0.25 µm, VDD 2.5 V, CL 1 pF, Fig. 2 drive, **Vin,ac = 2 mV, 1 kHz (unchanged)**.
- Free: Ib, all widths (fw ≥ 0.25 µm), Cc, Vin,dc in [1.2, 1.8] V.
- Guard: PM ≥ 60.5°, f3dB ≥ 101 kHz, A0 ≥ 20.5 dB, 2 mV transient within 0.81–1.79 V, DC-sweep gain ≥ 20.5 dB at Vout 0.8/1.8 V,
  saturation margin ≥ 30 mV at the chosen Vin,dc and at 1.2 and 1.8 V, SR ≥ 1.1 V/µs, Pdiss ≤ 2 mW.
- Additional rule: **model-artifact rule** — at each FET's own OP bias, ID(0.95 W)/ID(W) ≤ 0.99.
  Reason: this model's narrow-width VTH roll-off makes a low-overdrive 0.25 µm NMOS carry almost the same (even slightly more)
  current than a wider one (`wcheck.py`: Vgs 0.6 V → 8.987 µA @0.25 µm vs 8.980 µA @0.2625 µm).

## Files
| File | Role |
|---|---|
| `ev3.py` | Evaluator. Solves W7 (Mn5) so (Vout(+2 mV)+Vout(−2 mV))/2 = 1.30 V; solves Cc = smallest value with PM ≥ 60.6°; OP at Vin,dc, 1.2, 1.8; AC; DC sweep; optional 5 ms transient; buffer SR; `artifact()` width check. |
| `val.py` | Validation: Design A fixed → FoM 14,640.67 (= T-Spice); DC ±2 mV endpoints = transient (A: 1.66055/0.83772 both; B: 1.76112/0.83092 vs 0.83093). |
| `wcheck.py` | ID vs W sanity sweep of NMOS25/PMOS25. |
| `screen.py` → `screen.json` | 8192 Sobol designs (seed 2306317), cheap evaluator: 167 feasible, best 24,655. |
| `cmarun.py` → `cma1_noartifact.json` | CMA-ES without artifact rule (stopped; reference only, best 49,256 — also passes the rule). |
| `cmarun.py starts2.json 2000` → `cma2.json` | CMA-ES with artifact rule; 4 starts from different regions all converge to 49,210–49,259 (stopped after 4 of 9 starts, 8016 evaluations). |
| `finalize.py` → `final_max.json` | Round (W 0.01 µm, Ib 0.1 µA, Vdc 0.01 V, W7 0.01 µm, Cc ceil to 1 fF), full checks with all values fixed. Run with the first polish version (polish was a no-op, bug fixed afterwards). |
| `finalize.py` → `final_robust.json` | Same with polish inside a tighter internal window 0.817–1.783 V (margin for W7 quantisation), then verified against the real guard. |
| `sens.py` → `sens_max.json`, `sens_robust.json` | ±2 % sensitivity with W7, Cc fixed + W7 trim table. "wmin" fails in those tables are only 0.98 × 0.25 µm < 0.25 µm. |
| `summary.txt` | Final numbers for T-Spice comparison. |

## Results (ngspice; T-Spice confirmation pending)
- **Design C (max):** Mn1=Mn2=Mp1=Mp2=Mn3=Mn4=0.25u, Mp3=2.7u, Mn5=1.89u, I1=16.3u, Cc=313f, Vin_DC=1.8 V → **FoM 49,087**, transient 0.8113–1.7890 V.
- **Design D (robust):** Mn1=Mn2=Mp1=Mp2=0.25u, Mn3=0.26u, Mn4=0.28u, Mp3=2.65u, Mn5=1.88u, I1=16.9u, Cc=320f, Vin_DC=1.8 V → **FoM 48,183**, transient 0.8179–1.7843 V.
- Both: every guard check passes with all values fixed; full numbers in `summary.txt`.
- Fragility: ±2 % on Ib, Mn3, Mp1/2, Mp3, Mn5 (or Mn5 ±0.01 µm) moves Vout 14–60 mV and pushes the 2 mV transient outside 0.81/1.79 V; Mn5 ±0.01 µm stays inside the 0.80/1.80 V spec for Design D.
- ngspice ↔ T-Spice agreement was validated at 0.5 µm widths only (Design A, ≤ 0.3 %).
