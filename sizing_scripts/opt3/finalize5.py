"""Stage F: polish (cheap, coupled random moves) -> round to S-Edit values -> full verification with every value fixed
-> +-2 % sensitivity.  Usage: python3 finalize.py <cma json> <out json> [polish_evals]"""
import json, math, sys, random, time
from multiprocessing import Pool
from ev5 import eval_fig2, full_eval, violations, artifact, GUARD, WMIN
from cmarun5 import ev as cheap_ev, d2x, x2d

KEYS = ["Ib", "W8", "W5", "W1", "W3", "W6", "Vdc"]

def log(m): print(time.strftime("%H:%M:%S"), m, flush=True)

def rnd(d):
    return dict(Ib=round(d["Ib"], 1), W8=max(WMIN, round(d["W8"], 2)), W5=max(WMIN, round(d["W5"], 2)),
                W1=max(WMIN, round(d["W1"], 2)), W3=max(WMIN, round(d["W3"], 2)), W6=max(WMIN, round(d["W6"], 2)),
                Vdc=min(1.8, max(1.2, round(d["Vdc"], 2))))

def fix_and_verify(d):
    """Rounded free variables -> solve W7, Cc -> round W7 (0.01 um), Cc up to 1 fF -> full checks with all values fixed."""
    r0 = eval_fig2(d, full=False)
    if not r0.get("ok"):
        return None
    best = None
    w7c = round(r0["W7"], 2)
    for w7 in (w7c - 0.01, w7c, w7c + 0.01):          # pick the rounded W7 with the best-centred window
        cc = math.ceil(r0["Cc"] * 1000 - 1e-9) / 1000
        r = full_eval(d, w7fix=round(w7, 2), ccfix=cc)
        if not r.get("ok"):
            continue
        r["W7"] = round(w7, 2); r["Cc"] = cc
        key = (r["feas"], min(GUARD["vhi"] - r["vmax"], r["vmin"] - GUARD["vlo"]))
        if best is None or key > best[0]:
            best = (key, r)
    return best[1] if best else None

if __name__ == "__main__":
    src, out = sys.argv[1], sys.argv[2]
    npol = int(sys.argv[3]) if len(sys.argv) > 3 else 600
    H = json.load(open(src))["hist"]
    feas = sorted([x for x in H if x[1].get("feas")], key=lambda x: -x[1]["FoM"])
    # distinct top candidates
    tops = []
    for d, r in feas:
        if all(max(abs(a - b) for a, b in zip(d2x(d), d2x(t[0]))) > 0.1 for t in tops):
            tops.append((d, r))
        if len(tops) == 3:
            break
    log("top distinct cheap-feasible: " + "; ".join(f"{r['FoM']:.0f}" for _, r in tops))
    GUARD["vlo"], GUARD["vhi"] = 0.812, 1.788     # internal margin for W7 quantisation (14 mV per 0.01 um); polish only
    pool = Pool(2)
    polished = []
    random.seed(2306317)
    for ti, (d0, r0) in enumerate(tops):
        cur, curr = d0, dict(FoM=0.0)      # reference must be feasible under the polish guard
        sig = 0.03; n = 0
        while n < npol // len(tops):
            X = []
            for _ in range(12):
                x = d2x(cur)
                k = random.sample(range(7), random.choice((2, 3, 7)))
                for i in k:
                    x[i] += random.gauss(0, sig) * (0.6 if i == 6 else 1)
                X.append(x)
            res = pool.map(cheap_ev, X); n += len(res)
            ok = [(d, r) for d, r, f in res if r["feas"] and r["FoM"] > curr["FoM"] * 1.0002]
            if ok:
                cur, curr = max(ok, key=lambda t: t[1]["FoM"])
            else:
                sig = max(0.003, sig * 0.85)
        log(f"polish {ti}: {r0['FoM']:.0f} -> {curr['FoM']:.0f} (tight window)")
        if curr["FoM"] > 0:
            polished.append((cur, curr))
    pool.close(); pool.join()
    GUARD["vlo"], GUARD["vhi"] = 0.805, 1.795        # restore the original guard for every verification below
    pool = Pool(2)
    # round + full verification (also try neighbours of the rounded point to recover margin lost by rounding)
    final = []
    for cur, curr in polished:
        rd = rnd(cur)
        cands = [rd]
        for k in ("Ib", "W6", "W5", "W3", "W1", "W8"):
            for s in ((-3, -2, -1, 1, 2, 3) if k == "Ib" else (-1, 1)):
                c = dict(rd); c[k] = round(c[k] + s * (0.1 if k == "Ib" else 0.01), 2)
                if k != "Ib" and c[k] < WMIN:
                    continue
                cands.append(c)
        res = pool.map(fix_and_verify, cands)
        okr = [(c, r) for c, r in zip(cands, res) if r and r["feas"]]
        log(f"rounded variants feasible: {len(okr)}/{len(cands)}")
        if okr:
            final.append(max(okr, key=lambda t: t[1]["FoM"]))
    final.sort(key=lambda t: -t[1]["FoM"])
    json.dump(dict(polished=polished, final=final), open(out, "w"), indent=1)
    for c, r in final:
        log(f"FINAL FoM {r['FoM']:.0f} d={c} W7={r['W7']} Cc={r['Cc']} A0={r['A0']:.2f} f3={r['f3db']/1e3:.2f}k "
            f"PM={r['PM']:.2f} P={r['pd']*1e3:.4f}mW area={r['area']:.4f} tran=[{r['vmin']:.4f},{r['vmax']:.4f}] "
            f"SR={r['SRr']/1e6:.1f}/{r['SRf']/1e6:.1f} m={r['m0']:.3f}/{r['m12']:.3f}/{r['m18']:.3f} art={[round(a,4) for a in r['art']]}")
    pool.close()
