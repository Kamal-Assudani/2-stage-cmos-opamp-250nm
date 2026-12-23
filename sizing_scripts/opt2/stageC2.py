"""Stage C, part 2: use the remaining evaluation budget (800 total) for coupled moves.
Single-variable steps stalled at a point where PM and the transient lower limit are both binding;
moving two variables together (or a random multi-variable direction) can slide along those limits."""
import json, math, random, time, itertools
from multiprocessing import Pool
from stageBC import fe, KEYS, LO

def log(m): print(time.strftime("%H:%M:%S"), m, flush=True)

C = json.load(open("stageC.json"))
used = C["used"]; BUDGET = 800; left = BUDGET - used
cur, curr = C["best"]
log(f"start: FoM {curr['FoM']:.0f}, budget left {left}")
hist = []

def clamp(c):
    return {k: max(LO[k], round(v, 5)) for k, v in c.items()}

def run(cands):
    global left
    cands = cands[:left]
    with Pool(2) as p:
        res = p.map(fe, cands, chunksize=1)
    left -= len(res); hist.extend(res)
    return res

# pairwise moves
for f in (1.05, 1.02):
    improved = True
    while improved and left > 0:
        improved = False
        cands = []
        for a, b in itertools.combinations(KEYS, 2):
            for sa, sb in ((1, 1), (1, -1), (-1, 1), (-1, -1)):
                c = dict(cur); c[a] *= f ** sa; c[b] *= f ** sb
                c = clamp(c)
                if c != cur:
                    cands.append(c)
        res = run(cands)
        ok = [x for x in res if x[1].get("feas") and x[1]["FoM"] > curr["FoM"] * 1.0005]
        if ok:
            cur, curr = max(ok, key=lambda x: x[1]["FoM"]); improved = True
        log(f"pair step x{f}: left {left}, best FoM {curr['FoM']:.0f}")

# random multi-variable directions with the rest
random.seed(632)
sig = 0.04
while left > 0:
    cands = []
    for _ in range(min(10, left)):
        c = {k: cur[k] * math.exp(random.gauss(0, sig)) for k in KEYS}
        cands.append(clamp(c))
    res = run(cands)
    ok = [x for x in res if x[1].get("feas") and x[1]["FoM"] > curr["FoM"] * 1.0005]
    if ok:
        cur, curr = max(ok, key=lambda x: x[1]["FoM"])
    else:
        sig = max(0.01, sig * 0.8)
    log(f"random sigma {sig:.3f}: left {left}, best FoM {curr['FoM']:.0f}")

json.dump(dict(best=[cur, curr], hist=hist, used_total=BUDGET - left), open("stageC2.json", "w"))
log(f"DONE: total evaluations {BUDGET - left}; best FoM {curr['FoM']:.0f}")
log(json.dumps([cur, curr]))
