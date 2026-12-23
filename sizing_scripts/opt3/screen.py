"""Stage S: 8192-point scrambled Sobol screen (seed 2306317), cheap evaluator (W7 + Cc solved, DC endpoints)."""
import json, math, time
import numpy as np
from scipy.stats import qmc
from multiprocessing import Pool
from ev3 import eval_fig2, violations
RANGES = dict(Ib=(1, 100), W8=(0.25, 5), W5=(0.25, 10), W1=(0.25, 10), W3=(0.25, 10), W6=(0.5, 40))
VDC = (1.2, 1.8)
N = 8192
def design(u):
    d = {k: float(round(math.exp(math.log(lo) + ui * (math.log(hi) - math.log(lo))), 5)) for (k, (lo, hi)), ui in zip(RANGES.items(), u[:6])}
    d["Vdc"] = float(round(VDC[0] + u[6] * (VDC[1] - VDC[0]), 4))
    return d
def ev(d):
    r = eval_fig2(d, ccbis=4)
    v = violations(r, d)
    r.pop("mg0", None); r.pop("mg12", None); r.pop("mg18", None)
    r["vsum"] = sum(v.values()); r["feas"] = r["vsum"] == 0
    return d, r
if __name__ == "__main__":
    U = qmc.Sobol(d=7, scramble=True, seed=2306317).random(N)
    ds = [design(u) for u in U]
    t0 = time.time(); res = []
    with Pool(2) as p:
        for i, x in enumerate(p.imap_unordered(ev, ds, chunksize=8), 1):
            res.append(x)
            if i % 512 == 0:
                nf = sum(1 for _, r in res if r.get("feas"))
                bf = max([r["FoM"] for _, r in res if r.get("feas")] or [0])
                print(f"{time.strftime('%H:%M:%S')} {i}/{N} {time.time()-t0:.0f}s feasible {nf} bestFoM {bf:.0f}", flush=True)
                json.dump(res, open("screen.json", "w"))
    json.dump(res, open("screen.json", "w"))
    print("DONE", time.time() - t0, flush=True)
