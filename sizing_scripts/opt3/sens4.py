"""Stage S2: +-2 % sensitivity of a fixed, rounded design (W7, Cc fixed) + Mn5 (W7) trim table for T-Spice.
Usage: python3 sens.py <final json> <index> <out json>"""
import json, sys
from multiprocessing import Pool
from ev4 import full_eval

def job(a):
    tag, d, w7, cc = a
    r = full_eval(d, w7fix=w7, ccfix=cc)
    for k in ("mg0", "mg12", "mg18", "bias", "ids", "art_id"):
        r.pop(k, None)
    return tag, d, w7, cc, r

if __name__ == "__main__":
    c, r0 = json.load(open(sys.argv[1]))["final"][int(sys.argv[2])]
    w7, cc = r0["W7"], r0["Cc"]
    jobs = [("nominal", c, w7, cc)]
    for k in ("Ib", "W8", "W5", "W1", "W3", "W6"):
        for f in (0.98, 1.02):
            d2 = dict(c); d2[k] = c[k] * f; jobs.append((f"{k} x{f}", d2, w7, cc))
    for f in (0.98, 1.02):
        jobs.append((f"W7 x{f}", c, w7 * f, cc)); jobs.append((f"Cc x{f}", c, w7, cc * f))
    jobs.append(("Vdc -0.02", dict(c, Vdc=round(c["Vdc"] - 0.02, 3)), w7, cc))
    for dw in (-0.02, -0.01, 0.01, 0.02):
        jobs.append((f"W7 {dw:+.2f}um", c, round(w7 + dw, 2), cc))
    with Pool(2) as p:
        out = p.map(job, jobs)
    json.dump(out, open(sys.argv[3], "w"), indent=1)
    for tag, d, w, ccx, r in out:
        if not r.get("ok"):
            print(f"{tag:12s} SIM FAIL {r.get('err')}"); continue
        print(f"{tag:12s} FoM={r['FoM']:7.0f} A0={r['A0']:6.2f} f3={r['f3db']/1e3:7.2f}k PM={r['PM']:6.2f} P={r['pd']*1e3:.4f} "
              f"Vout={r['vout']:.4f} tran=[{r['vmin']:.4f},{r['vmax']:.4f}] m={min(r['m0'],r['m12'],r['m18']):.3f} "
              f"{'PASS' if r['feas'] else 'FAIL ' + ','.join(r['viol'])}")
