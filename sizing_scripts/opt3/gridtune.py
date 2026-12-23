"""Re-centre Design F on the 25 nm width grid (S-Edit schematic): W1=W3=W8=0.35 fixed; scan W5, W6, W7 (25 nm), Ib (0.1 uA);
Cc solved (PM >= 60.35 at every Vin,dc 1.2..1.8, ev5) then ceil to 1 fF; Vin,dc = 1.8. Cheap check (DC endpoints = transient)."""
import json, itertools, math
from multiprocessing import Pool
from ev5 import eval_fig2, violations
def job(a):
    w5, w6, w7, ib = a
    d = dict(Ib=ib, W8=0.35, W5=w5, W1=0.35, W3=0.35, W6=w6, Vdc=1.8)
    r = eval_fig2(d, w7fix=w7)
    if not r.get("ok"): return None
    v = violations(r, d)
    return dict(d=d, W7=w7, Cc=r["Cc"], FoM=r["FoM"], vmin=r["vmin_dc"], vmax=r["vmax_dc"], A0=r["A0"], PM=r["PM"],
                feas=sum(v.values()) == 0, viol=[k for k, x in v.items() if x > 0 and k != "art"])
W5 = [0.375, 0.4, 0.425, 0.45, 0.475]
W6 = [3.5, 3.525, 3.55, 3.575, 3.6, 3.625]
W7 = [2.45, 2.475, 2.5, 2.525, 2.55, 2.575, 2.6]
IB = [round(19.0 + 0.1 * k, 1) for k in range(25)]
jobs = list(itertools.product(W5, W6, W7, IB))
with Pool(2) as p:
    out = [x for x in p.map(job, jobs, chunksize=8) if x]
json.dump(out, open("gridtune.json", "w"))
ok = [x for x in out if x["feas"] or x["viol"] == []]
ok = [x for x in out if not [k for k in x["viol"]]]
for x in ok: x["mm"] = min(1.795 - x["vmax"], x["vmin"] - 0.805)
print(len(jobs), "grid points;", len(ok), "pass the guard (window 0.805-1.795, PM>=60.25 ICMR, etc.)")
for x in sorted(ok, key=lambda x: -x["FoM"])[:12]:
    print(f"FoM={x['FoM']:.0f} W5={x['d']['W5']} W6={x['d']['W6']} W7={x['W7']} Ib={x['d']['Ib']} Cc={x['Cc']:.4f} tran=[{x['vmin']:.4f},{x['vmax']:.4f}] margin={x['mm']*1e3:.1f}mV A0={x['A0']:.1f}")
print("--- best with >= 5 mV margin to the guard on both sides")
for x in sorted([x for x in ok if x["mm"] >= 0.005], key=lambda x: -x["FoM"])[:6]:
    print(f"FoM={x['FoM']:.0f} W5={x['d']['W5']} W6={x['d']['W6']} W7={x['W7']} Ib={x['d']['Ib']} Cc={x['Cc']:.4f} tran=[{x['vmin']:.4f},{x['vmax']:.4f}] margin={x['mm']*1e3:.1f}mV A0={x['A0']:.1f}")
