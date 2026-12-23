"""Stage D: round to S-Edit-enterable values, re-verify all six checks with Mn5 fixed, +-2 % sensitivity."""
import json, math
from multiprocessing import Pool
from ev import eval_fig2, eval_sr, GUARD, WMIN, area

def check(d, w7):
    r = eval_fig2(d, full=True, w7fix=w7)
    if not r.get("ok"):
        return r
    s = eval_sr(d, w7) or dict(SRr=0, SRf=0)
    r.update(s)
    g = GUARD
    r["checks"] = dict(
        sat_1p5=r["m15"] >= g["sat"], sat_1p2=r["m12"] >= g["sat"], sat_1p8=r["m18"] >= g["sat"],
        gain=r["A0dB"] >= g["A0dB"], f3db=r["f3db"] >= g["f3db"], PM=r["PM"] >= g["PM"], power=r["pd"] <= g["pd"],
        tran=(r["vmax"] <= g["vhi"] and r["vmin"] >= g["vlo"]),
        vout_range=(20 * math.log10(r["g08"]) >= g["gain_end_dB"] and 20 * math.log10(r["g18"]) >= g["gain_end_dB"]),
        SR=min(r["SRr"], r["SRf"]) >= g["SR"], wmin=min(list(d.values())[1:6] + [w7]) >= WMIN)
    r["feas"] = all(r["checks"].values())
    return r

def job(a):
    d, w7, tag = a
    return tag, d, w7, check(d, w7)

if __name__ == "__main__":
    best_d, best_r = json.load(open("stageC2.json"))["best"]
    rd = dict(Ib=round(best_d["Ib"], 1), W8=round(best_d["W8"], 2), W5=round(best_d["W5"], 2), W1=round(best_d["W1"], 2),
              W3=round(best_d["W3"], 2), W6=round(best_d["W6"], 2), Cc=round(best_d["Cc"], 3))
    # re-solve Mn5 for the rounded design at the same centring target, then round it
    r0 = eval_fig2(rd, vt=best_r["vt"], full=True)
    w7 = round(r0["W7"], 2)
    jobs = [(rd, w7, "nominal")]
    for k in rd:
        for f in (0.98, 1.02):
            d2 = dict(rd); d2[k] = rd[k] * f; jobs.append((d2, w7, f"{k} x{f}"))
    for f in (0.98, 1.02):
        jobs.append((rd, w7 * f, f"W7 x{f}"))
    with Pool(2) as p:
        out = p.map(job, jobs)
    json.dump(out, open("stageD.json", "w"), indent=1)
    for tag, d, w, r in out:
        if not r.get("ok"):
            print(tag, "SIM FAIL", r.get("err")); continue
        bad = [k for k, v in r["checks"].items() if not v]
        print(f"{tag:12s} FoM={r['FoM']:8.0f} A0={r['A0dB']:.3f}dB f3={r['f3db']/1e3:.2f}k PM={r['PM']:.3f} "
              f"P={r['pd']*1e3:.4f}mW A={r['area']:.4f} vout={r['vout']:.4f} tran=[{r['vmin']:.4f},{r['vmax']:.4f}] "
              f"g08={r['g08']:.1f} g18={r['g18']:.1f} SR={r['SRr']/1e6:.1f}/{r['SRf']/1e6:.1f} "
              f"m={r['m15']:.3f}/{r['m12']:.3f}/{r['m18']:.3f} {'PASS' if r['feas'] else 'FAIL '+str(bad)}")
    print("ROUNDED DESIGN:", rd, "W7 =", w7)
