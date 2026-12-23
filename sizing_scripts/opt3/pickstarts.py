import json, math
from cmarun import d2x
S = json.load(open("screen.json"))
ok = [(d, r) for d, r in S if r.get("ok") and r.get("FoM")]
feas = sorted([x for x in ok if x[1]["feas"]], key=lambda x: -x[1]["FoM"])
near = sorted([x for x in ok if not x[1]["feas"]], key=lambda x: -math.log(x[1]["FoM"]) + 20 * x[1]["vsum"])
print("screen:", len(S), "ok", len(ok), "feasible", len(feas))
for d, r in feas[:10]:
    print(round(r["FoM"]), {k: round(v, 3) for k, v in d.items()}, "A0", round(r["A0"], 1), "f3k", round(r["f3db"]/1e3), "Cc", round(r["Cc"], 3), "W7", round(r["W7"], 3), "P", round(r["pd"]*1e3, 3), "area", round(r["area"], 3))
starts = []
def far(d):
    return all(max(abs(a - b) for a, b in zip(d2x(d), d2x(s))) > 0.35 for s in starts)
for d, r in feas:
    if far(d): starts.append(d)
    if len(starts) == 5: break
for d, r in near:
    if far(d): starts.append(d)
    if len(starts) == 6: break
starts.append(dict(Ib=38.1, W8=0.53, W5=0.71, W1=0.39, W3=0.62, W6=5, Vdc=1.5))          # Design B
starts.append(dict(Ib=30, W8=0.25, W5=0.5, W1=0.25, W3=0.4, W6=3, Vdc=1.5))               # floor-width seed
json.dump(starts, open("starts.json", "w"), indent=1)
print(len(starts), "starts")
