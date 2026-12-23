"""Stage C3: multi-start CMA-ES on penalised -log(FoM). Cheap evaluator (W7 + Cc solved; DC endpoints = 2 mV transient).
Variables x = [ln Ib, ln W8, ln W5, ln W1, ln W3, ln W6, Vdc/0.3].  Seeds fixed for reproducibility."""
import json, math, time, sys
import numpy as np
import cma
from multiprocessing import Pool
from ev5 import eval_fig2, violations, WMIN, artifact

KEYS = ["Ib", "W8", "W5", "W1", "W3", "W6"]
LB = [math.log(0.5)] + [math.log(WMIN)] * 5 + [1.2 / 0.3]
UB = [math.log(200), math.log(10), math.log(20), math.log(20), math.log(20), math.log(60), 1.8 / 0.3]
PEN = 20.0

def x2d(x):
    d = {k: float(math.exp(x[i])) for i, k in enumerate(KEYS)}
    d["Vdc"] = float(x[6] * 0.3)
    return d

def d2x(d):
    return [math.log(d[k]) for k in KEYS] + [d["Vdc"] / 0.3]

def ev(x):
    d = x2d(x)
    r = eval_fig2(d)
    if r.get("ok"):
        r["art"] = artifact(r, d)
    v = violations(r, d)
    for k in ("mg0", "mg12", "mg18"):
        r.pop(k, None)
    vs = sum(v.values())
    r["vsum"] = vs; r["feas"] = (vs == 0)
    f = (-math.log(r["FoM"]) if r.get("FoM") and r["FoM"] > 0 else 0.0) + PEN * vs + (10 if not r.get("ok") else 0)
    return d, r, f

def log(m):
    print(time.strftime("%H:%M:%S"), m, flush=True)

if __name__ == "__main__":
    starts = json.load(open(sys.argv[1]))
    maxfe = int(sys.argv[2]); out = sys.argv[3]
    SIG0 = float(sys.argv[4]) if len(sys.argv) > 4 else 0.25
    hist = []; summary = []
    pool = Pool(2)
    for si, s in enumerate(starts):
        x0 = [min(max(a, lo + 1e-6), hi - 1e-6) for a, lo, hi in zip(d2x(s), LB, UB)]
        es = cma.CMAEvolutionStrategy(x0, SIG0, dict(bounds=[LB, UB], seed=632 + si, popsize=12, verbose=-9,
                                                    CMA_stds=[1, 1, 1, 1, 1, 1, 0.6], tolfun=1e-5, tolx=1e-4))
        best = None; nfe = 0; g = 0
        while not es.stop() and nfe < maxfe:
            X = es.ask()
            res = pool.map(ev, X)
            es.tell(X, [f for _, _, f in res])
            nfe += len(res); g += 1
            for d, r, f in res:
                hist.append([d, r])
                if r["feas"] and (best is None or r["FoM"] > best[1]["FoM"]):
                    best = (d, r)
            if g % 20 == 0:
                log(f"start {si} gen {g} nfe {nfe} best feasible FoM {best[1]['FoM'] if best else 0:.0f}")
        log(f"start {si} END nfe {nfe} stop={es.stop()} best {best[1]['FoM'] if best else 0:.0f} {best[0] if best else ''}")
        summary.append(best)
        json.dump(dict(summary=summary, hist=hist), open(out, "w"))
    pool.close()
    log("DONE")
