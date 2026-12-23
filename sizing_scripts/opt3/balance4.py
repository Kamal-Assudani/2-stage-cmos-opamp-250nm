"""Around the rounded best (final4.json), look for a rounded variant with a better-centred 2 mV window (FoM within ~1 %)."""
import json, math
from multiprocessing import Pool
from ev4 import eval_fig2, full_eval, GUARD
c0, r0 = json.load(open("final4.json"))["final"][0]
def job(a):
    d, w7 = a
    q = eval_fig2(d)
    if not q.get("ok"): return None
    cc = math.ceil(q["Cc"] * 1000 - 1e-9) / 1000
    r = full_eval(d, w7fix=w7, ccfix=cc)
    if not r.get("ok"): return None
    for k in ("mg0", "mg12", "mg18", "bias", "ids", "art_id"): r.pop(k, None)
    return d, w7, cc, r
jobs = []
for dib in (-0.3, -0.2, -0.1, 0, 0.1, 0.2, 0.3):
    for dw in (-0.01, 0, 0.01):
        d = dict(c0, Ib=round(c0["Ib"] + dib, 1)); jobs.append((d, round(r0["W7"] + dw, 2)))
with Pool(2) as p:
    out = [x for x in p.map(job, jobs) if x]
out.sort(key=lambda x: -x[3]["FoM"])
for d, w7, cc, r in out:
    mm = min(GUARD["vhi"] - r["vmax"], r["vmin"] - GUARD["vlo"])
    print(f"Ib={d['Ib']} W7={w7} Cc={cc} FoM={r['FoM']:.0f} tran=[{r['vmin']:.4f},{r['vmax']:.4f}] minmargin={mm*1e3:.1f}mV feas={r['feas']} {list(r['viol'])}")
json.dump(out, open("balance4.json", "w"), indent=1)
