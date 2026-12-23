"""Convert the opamp_G_* T-Spice 2019.2 .tsdat waveforms to CSV.
Usage: python tsdat_to_csv.py <folder with the opamp_G_* run folders> <output folder>

.tsdat layout: 24-byte header, then little-endian float64 in equal blocks. Each block holds its
columns one after another (x axis, then signals in .print order). The last block is zero-padded."""
import array, csv, pathlib, sys

AC = ["freq_Hz", "vdb_Vout_dB", "vp_Vout_deg"]
RUNS = {  # run: (columns, blocks)
    "opamp_G_ac": (AC, 1),
    "opamp_G_ac_cm135": (AC, 1),
    "opamp_G_dcsweep": (["Vin_AC_V", "Vout_V"], 1),
    "opamp_G_tran": (["time_s", "Vout_V", "Vin1_V", "Vin2_V"], 2),
    "opamp_G_buf_sr": (["time_s", "Vout_V", "Vin_step_V"], 2),
}

src, dst = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
dst.mkdir(parents=True, exist_ok=True)

for run, (cols, blocks) in RUNS.items():
    data = array.array("d", (src / run / f"{run}.tsdat").read_bytes()[24:])
    size = len(data) // blocks
    n = size // len(cols)
    rows = [[data[b * size + c * n + i] for c in range(len(cols))] for b in range(blocks) for i in range(n)]
    rows = [r for r in rows if any(r)]  # drop the padding
    with open(dst / f"{run}.csv", "w", newline="") as f:
        out = csv.writer(f)
        out.writerow(cols)
        out.writerows([f"{v:.9g}" for v in r] for r in rows)
    print(f"{run}.csv: {len(rows)} rows")
