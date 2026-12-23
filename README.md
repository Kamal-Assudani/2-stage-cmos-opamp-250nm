# Two-stage CMOS op amp, 250 nm

Course project for EE 632 Analog Integrated Circuit Design, IIT Goa, November 2026.
An NMOS-input, Miller-compensated two-stage op amp, drawn in Tanner S-Edit and simulated in T-Spice 2019.2 with the Tanner Generic 250 nm models.
Full results: [report](report/Project_Report_AnalogIC_Kamal_2306317.pdf).

![Op amp and input network](report/figures_white/fig03_full_testbench_schematic.png)

## Results

T-Spice, TT corner, 27 C, VDD = 2.5 V, CL = 1 pF, Vin,dc = 1.8 V unless stated.

| Specification | Required | Simulated |
|---|---|---|
| Voltage gain A0 | >= 20 dB | 42.14 dB (127.9 V/V) |
| 3 dB frequency | >= 100 kHz | 204.2 kHz |
| Phase margin | >= 60 deg | 61.05 deg; 60.34 deg at Vin,dc = 1.35 V |
| Slew rate (unity-gain buffer, 10-90 %) | >= 1 V/us | 47.4 rising, 44.4 falling V/us |
| Output range | 0.8 to 1.8 V | gain >= 82 V/V at 0.8, 1.3 and 1.8 V |
| Input common-mode range | 1.2 to 1.8 V | all devices saturated at both ends |
| Power | <= 2 mW | 0.380 mW |
| Area, sum of W x L | none | 2.0625 um^2 |

FoM = A0 (V/V) x f3dB (kHz) / (area (um^2) x power (mW)) = **33,322**

## Final design (Design G)

All L = 0.25 um. Ib = 20.4 uA, Cc = 341 fF.

| Schematic name | Role | W (um) |
|---|---|---|
| Mn1, Mn2 | NMOS input pair | 0.35 |
| Mp1, Mp2 | PMOS mirror load | 0.35 |
| Mn3 | tail current source | 0.425 |
| Mp3 | second-stage common source | 3.575 |
| Mn5 | second-stage current sink | 2.5 |
| Mn4 | bias diode | 0.35 |

Vin1 (gate of Mn1) is the inverting input and Vin2 the non-inverting input.

Assumptions: NMOS bulk to Gnd, PMOS bulk to VDD, PDK default source/drain parasitics, one finger per device. Area uses the drawn W and leaves out Cc.

## Folders

| Folder | Contents |
|---|---|
| `report/` | Final report and its figures |
| `tanner/` | S-Edit library: cells `OP_AMP_schematic` (main) and `OP_AMP_buffer` (slew rate) |
| `netlists/` | The seven exported T-Spice netlists |
| `results/` | T-Spice output for each run |
| `waveforms/` | The plotted curves as CSV, readable without Tanner |
| `sizing_scripts/` | ngspice/Python scripts used to choose the device sizes |
| `tools/` | `tsdat_to_csv.py`, which made the CSV files |

## Runs

| Run | Analysis | Vin,dc |
|---|---|---|
| `opamp_G_op` | operating point | 1.8 V |
| `opamp_G_op_cm12` | operating point, low end of the ICMR | 1.2 V |
| `opamp_G_ac` | AC | 1.8 V |
| `opamp_G_ac_cm135` | AC, worst-case phase margin | 1.35 V |
| `opamp_G_tran` | transient, 2 mV 1 kHz input | 1.8 V |
| `opamp_G_dcsweep` | DC sweep of the input | 1.8 V |
| `opamp_G_buf_sr` | slew rate, buffer cell, 1.2 to 1.8 V step | |

`.op` holds the device tables, `.measure` the measured values to 5 digits, and `.tsmeas` the same values in full precision (little-endian float64 from byte 32, in `.measure` order). The report tables need the `.tsmeas` values.

The AC source drives a 2 V differential input, so gain (dB) = vdb(Vout) - 6.0206, and unity gain is where vdb(Vout) = 6.0206.

## Re-running in Tanner

1. Install Tanner 2019.2 with its Generic_250nm process. The process and its models are not included here.
2. In `tanner/lib.defs`, change the `C:\Users\kamal\...` paths to your own installation.
3. Open `tanner/lib.defs` in S-Edit. In Setup SPICE Simulation, change the Library Files, netlist and results paths too.
4. Paste the commands at the end of the matching file in `netlists/` into Additional SPICE Commands and set Vin_DC from the table above. `OP_AMP_schematic` is saved in its DC-sweep state.

What cost time the first time:

- SPICE lines go in Additional SPICE Commands. The S-Edit command console takes Tcl.
- Tick "Run with no analysis chosen" when the analysis is written as a command.
- Define `VDD_src` exactly once; a second one stops the run.
- `.measure ... deriv ... when` is not accepted by T-Spice 2019.2.
- The model subtracts 40 nm from the drawn width.
- Mn5 sets the DC output voltage, so trim the output there.

## How the sizes were chosen

I set the specifications, free variables and design limits, and searched for the highest FoM that still meets all of them. The search runs the same circuit in ngspice through the Python scripts in `sizing_scripts/`. I then drew the chosen design in S-Edit and verified it in T-Spice.

| Design | Minimum W | FoM | Simulated in | Outcome |
|---|---|---|---|---|
| A | 0.5 um | 14,640 | T-Spice | first complete design |
| B | 0.375 um limit | 21,742 | ngspice | not used |
| C | 0.25 um | 49,087 | ngspice | not used |
| D | 0.25 um | 48,183 | ngspice | phase margin drops to 59.84 deg at Vin,dc = 1.325 V |
| E | 0.35 um | 32,582 | ngspice | meets all specifications |
| F | 0.35 um | 33,273 | ngspice | meets all specifications |
| **G** | 0.35 um, 25 nm grid | **33,322** | T-Spice | final |

G comes from `sizing_scripts/opt3/gridtune.py`: 5,250 grid points, of which 233 pass every check with at least 5 mV of output-swing margin to the search limits. G has the highest FoM of those 233. `sizing_scripts/opt3/verify_G.txt` is the full check of G. The two README files inside `sizing_scripts/` were written before Design G and stop at Designs B and D.

To repeat the check of G on Linux or WSL with ngspice 42:

```
cd sizing_scripts/opt3
export DESIGN='{"Ib":20.4,"W8":0.35,"W5":0.425,"W1":0.35,"W3":0.35,"W6":3.575,"W7":2.5,"Cc":0.341,"Vdc":1.8}'
PMG=60.25 python3 verify_design.py
```

This needs `sizing_scripts/gen250_tt.mod`, which is not included because it is copied from Tanner's model library. To make it, take the NMOS25 and PMOS25 model blocks from `Generic_250nm.lib`, substitute the TT corner values, and change LEVEL 49 to 8. The large search logs (28 MB) are also left out.

## Limits

- One corner (TT) and one temperature (27 C). No mismatch, supply variation or layout.
- The bias current is an ideal source.
- The output swing has little margin. A 2 mV input gives 0.812 to 1.786 V, and changing Mn5 by 25 nm pushes the output outside 0.8 to 1.8 V.
- Phase margin is 0.34 deg above the limit at Vin,dc = 1.35 V.
