import verify_D as V
from ev3 import _run, _nums
res = {}
for cc in (0.320, 0.322, 0.324, 0.326, 0.328, 0.330, 0.332, 0.334, 0.336, 0.338):
    V.CC = cc
    pms = []; nom = None
    for k in range(25):
        v = round(1.2 + 0.025 * k, 3)
        o = _run(V.fig2(v), 30); a = _nums(o, "AC"); p, vo = _nums(o, "OPG")
        pm = 180 - (a[1] - a[4]); pms.append((pm, v))
        if abs(v - 1.8) < 1e-9: nom = (a, p)
    a, p = nom; A0 = 10 ** (a[0] / 20)
    fom = A0 * a[2] / 1e3 / (1.5175 * p * 1e3)
    mn = min(pms)
    print(f"Cc={cc*1000:.0f}f  min PM over ICMR = {mn[0]:.3f} deg at Vin,dc={mn[1]:.3f}  PM@1.8={180-(a[1]-a[4]):.3f}  f3@1.8={a[2]/1e3:.2f}k  FoM={fom:.0f}", flush=True)
