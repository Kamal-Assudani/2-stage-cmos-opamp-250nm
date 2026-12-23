"""Steps 1-3: top-10 distinct 0.25-um designs -> 350n (clamp and scale) -> re-solve W7/Cc under ev5 -> rank."""
import json, math
from multiprocessing import Pool
from cmarun5 import ev, d2x
WK = ("W1", "W3", "W5", "W6", "W8")
pool = []
for f in ("cma2.json", "cma1_noartifact.json"):
    pool += [(d, r) for d, r in json.load(open(f))["hist"] if r.get("feas")]
pool += [(d, r) for d, r in json.load(open("screen.json")) if r.get("feas")]
pool.sort(key=lambda x: -x[1]["FoM"])
top = []
for d, r in pool:
    if all(max(abs(a - b) for a, b in zip(d2x(d), d2x(t[0]))) > 0.10 for t in top):
        top.append((d, r))
    if len(top) == 10: break
print("TOP-10 distinct 0.25-um designs (cheap FoM at 0.25 um):")
for d, r in top: print(f"  {r['FoM']:.0f}", {k: round(v, 3) for k, v in d.items()})
cands = []
for i, (d, r) in enumerate(top):
    c = dict(d); [c.__setitem__(k, max(0.35, d[k])) for k in WK]; cands.append((f"T{i}-clamp", c))
    s = 0.35 / min(d[k] for k in WK); c2 = dict(d); [c2.__setitem__(k, d[k] * s) for k in WK]; c2["Ib"] = d["Ib"] * s
    cands.append((f"T{i}-scale x{s:.3f}", c2))
with Pool(2) as p:
    res = p.map(ev, [d2x(c) for _, c in cands])
rows = sorted(zip(cands, res), key=lambda x: x[1][2])
print("\n350n conversions (penalised objective order):")
for (tag, c), (d, r, f) in rows:
    print(f"  {tag:16s} FoM={r.get('FoM', 0):7.0f} feas={r['feas']} vsum={r['vsum']:.3f} A0={r.get('A0', 0):.1f} PM={r.get('PM', 0):.2f} Cc={r.get('Cc', 0):.3f}")
starts = [c for (tag, c), _ in rows[:10]]
json.dump(starts, open("starts5.json", "w"), indent=1)
