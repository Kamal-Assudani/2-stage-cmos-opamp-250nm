"""Stage A: screen 4000 designs (scrambled Sobol, log-uniform ranges, seed fixed for reproducibility)."""
import json, math, time, sys
import numpy as np
from scipy.stats import qmc
from multiprocessing import Pool
from ev import eval_fig2, WMIN

RANGES = dict(Ib=(1, 100), W8=(WMIN, 10), W5=(WMIN, 20), W1=(WMIN, 20), W3=(WMIN, 20), W6=(WMIN, 60), Cc=(0.05, 3))
KEYS = list(RANGES)
N = 4000

def design(u):
    return {k: float(round(math.exp(math.log(lo) + ui * (math.log(hi) - math.log(lo))), 4))
            for (k, (lo, hi)), ui in zip(RANGES.items(), u)}

def ev(d):
    r = eval_fig2(d, vt=1.3, full=False)
    return d, r

if __name__ == "__main__":
    U = qmc.Sobol(d=len(KEYS), scramble=True, seed=632).random(N)
    ds = [design(u) for u in U]
    t0 = time.time(); res = []
    with Pool(2) as p:
        for i, x in enumerate(p.imap_unordered(ev, ds, chunksize=4), 1):
            res.append(x)
            if i % 250 == 0:
                print(f"{i}/{N} done, {time.time()-t0:.0f} s", flush=True)
                json.dump(res, open("stageA.json", "w"))
    json.dump(res, open("stageA.json", "w"))
    print("DONE", len(res), f"{time.time()-t0:.0f} s")
