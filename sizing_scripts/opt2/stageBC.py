"""Stage B: full 6-check evaluation of the best 200 Stage-A designs.
   Stage C: constrained coordinate pattern search, 800 full evaluations in total."""
import json, math, time, sys
from multiprocessing import Pool
from ev import full_eval, WMIN, GUARD

KEYS = ["Ib", "W8", "W5", "W1", "W3", "W6", "Cc"]
LO = dict(Ib=0.1, W8=WMIN, W5=WMIN, W1=WMIN, W3=WMIN, W6=WMIN, Cc=0.01)

def fe(d):
    try:
        return d, full_eval(d)
    except Exception as e:
        return d, dict(ok=False, err=repr(e), feas=False)

def log(msg):
    print(time.strftime("%H:%M:%S"), msg, flush=True)

if __name__ == "__main__":
    A = json.load(open("stageA.json"))
    pre = []
    for d, r in A:
        if not r.get("ok"):
            continue
        if (abs(r["vout"] - 1.3) < 0.02 and r["W7"] >= WMIN * 1.0001 and r["W7"] < 79
                and min(r["m15"], r["m12"], r["m18"]) >= GUARD["sat"] and r["A0dB"] >= GUARD["A0dB"]
                and r["f3db"] >= GUARD["f3db"] and r["PM"] >= GUARD["PM"] - 1 and r["pd"] <= GUARD["pd"]
                and r["A0"] <= 135):          # 2 mV transient can only fit if A0*4mV <~ 0.48 V (+ slack)
            pre.append((d, r))
    pre.sort(key=lambda x: -x[1]["FoM"])
    log(f"Stage A: {len(A)} screened, {len(pre)} pass OP/AC/ICMR/power pre-filter; full-checking top 200")
    pre = pre[:200]
    # known-feasible seeds: the verified T-Spice design and the earlier low-gain search results (0.5 um floor, valid here)
    seeds = [dict(Ib=40, W8=0.5, W5=0.75, W1=0.5, W3=0.5, W6=5, Cc=0.4)]
    try:
        for d, r in json.load(open("../opt/lg_stage2.json"))[:15]:
            seeds.append({k: d[k] for k in KEYS})
    except Exception as e:
        log(f"no lg seeds: {e}")
    pre = [(s, None) for s in seeds] + pre
    with Pool(2) as p:
        B = p.map(fe, [d for d, _ in pre], chunksize=2)
    json.dump(B, open("stageB.json", "w"))
    feas = sorted([x for x in B if x[1].get("feas")], key=lambda x: -x[1]["FoM"])
    log(f"Stage B: {len(feas)}/{len(B)} pass all six checks; best FoM {feas[0][1]['FoM']:.0f}" if feas else "Stage B: none feasible")
    for d, r in feas[:5]:
        log(f"   {d}  FoM={r['FoM']:.0f} W7={r['W7']:.3f} A0={r['A0']:.1f} f3={r['f3db']/1e3:.1f}k PM={r['PM']:.2f} P={r['pd']*1e3:.4f}mW A={r['area']:.3f}")

    # ---- Stage C ----
    BUDGET = 800
    starts = []
    for d, r in feas:                     # pick distinct starting points (skip near-duplicates)
        if all(max(abs(math.log(d[k] / s[0][k])) for k in KEYS) > 0.15 for s in starts):
            starts.append((d, r))
        if len(starts) == 3:
            break
    used = 0; hist = []
    best_all = None
    per_start = BUDGET // max(len(starts), 1)
    for si, (d0, r0) in enumerate(starts):
        cur, curr = dict(d0), r0
        lim = per_start if si < len(starts) - 1 else BUDGET - used
        n = 0
        for f in (1.25, 1.1, 1.05, 1.02, 1.01):
            improved = True
            while improved and n < lim:
                improved = False
                cands = []
                for k in KEYS:
                    for m in (f, 1 / f):
                        v = round(cur[k] * m, 5)
                        if v < LO[k]:
                            v = LO[k]
                        if v == cur[k]:
                            continue
                        c = dict(cur); c[k] = v; cands.append(c)
                cands = cands[: lim - n]
                with Pool(2) as p:
                    res = p.map(fe, cands, chunksize=1)
                n += len(res); used += len(res)
                hist += res
                ok = [x for x in res if x[1].get("feas") and x[1]["FoM"] > curr["FoM"] * 1.0005]
                if ok:
                    cur, curr = max(ok, key=lambda x: x[1]["FoM"])
                    improved = True
                log(f"C start{si} step x{f}: evals {n}/{lim} (total {used}/{BUDGET}) best FoM {curr['FoM']:.0f}")
            if n >= lim:
                break
        log(f"C start{si} finished: FoM {curr['FoM']:.0f}  {cur}  W7={curr['W7']:.4f}")
        if best_all is None or curr["FoM"] > best_all[1]["FoM"]:
            best_all = (cur, curr)
        json.dump(dict(best=best_all, hist=hist, used=used), open("stageC.json", "w"))
    log(f"Stage C done: {used} evaluations; best FoM {best_all[1]['FoM']:.0f}")
    log(json.dumps(best_all))
