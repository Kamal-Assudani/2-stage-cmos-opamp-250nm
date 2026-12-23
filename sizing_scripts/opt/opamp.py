"""
EE 632 two-stage op amp -- evaluation on the real Generic_250nm TT model (NMOS25/PMOS25, BSIM3v3.3)
via ngspice. Topology = Project.pdf Fig. 1, input = Fig. 2 (Vin1 = Vdc + vac, Vin2 = Vdc - vac).

Reproducible: python3 opamp.py  (needs ngspice, ../gen250_tt.mod)

Stated assumptions (also in the report):
  * NMOS bulk -> GND, PMOS bulk -> VDD
  * Drain/source parasitics = Generic_250nm PDK nmos25/pmos25 symbol defaults (EstParasitics = true):
      ad = as = fw*650n ; pd = ps = fw*2 + 1.3u ; nrd = nrs = 650n/fw   (fw = finger width = W, fingers = 1)
  * Gain = Vout / (Vin2 - Vin1) magnitude; AC source on Vin,ac = 1 -> differential = 2, so divide by 2
"""
import subprocess, re, os, tempfile, math

MOD = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "gen250_tt.mod")
def fet(name, d, g, s, b, model, w, l=0.25):
    a = w * 0.65          # um^2  (fw*650n)
    p = 2 * w + 1.3       # um    (fw*2+1.3u)
    nr = 0.65 / w         # squares (650n/fw)
    return (f"{name} {d} {g} {s} {b} {model} W={w}u L={l}u "
            f"AS={a:.5f}p AD={a:.5f}p PS={p:.5f}u PD={p:.5f}u NRD={nr:.5f} NRS={nr:.5f}")


def netlist(d, vdc=1.5, analyses=""):
    return f"""* two-stage op amp
.include {MOD}
VDD vdd 0 2.5
Vdc cm 0 {vdc}
Vac in1 cm dc 0 ac 1 sin(0 {d.get('vac', 2e-3)} 1k)
E1 in2 cm in1 cm -1
Ib vdd nb {d['Ib']}u
{fet('M8','nb','nb','0','0','NMOS25',d['W8'])}
{fet('M5','tail','nb','0','0','NMOS25',d['W5'])}
{fet('M1','n1','in1','tail','0','NMOS25',d['W1'])}
{fet('M2','x','in2','tail','0','NMOS25',d['W1'])}
{fet('M3','n1','n1','vdd','vdd','PMOS25',d['W3'])}
{fet('M4','x','n1','vdd','vdd','PMOS25',d['W3'])}
{fet('M6','out','x','vdd','vdd','PMOS25',d['W6'])}
{fet('M7','out','nb','0','0','NMOS25',d['W7'])}
Cc x out {d['Cc']}p
CL out 0 1p
.control
{analyses}
.endc
.end
"""


def run(text):
    with tempfile.NamedTemporaryFile("w", suffix=".cir", delete=False) as f:
        f.write(text)
        fn = f.name
    out = subprocess.run(["ngspice", "-b", fn], capture_output=True, text=True).stdout
    os.unlink(fn)
    return out


def grab(out, key):
    m = re.search(rf"^{re.escape(key)}\s*=\s*(\S+)", out, re.M)
    return float(m.group(1)) if m else float("nan")


OP = """op
print v(out) v(x) v(n1) v(tail) v(nb)
let pd = 2.5*(-i(VDD))
print pd
""" + "\n".join(
    f"""let m{i}_id = abs(@m{i}[id])
let m{i}_vds = abs(@m{i}[vds])
let m{i}_vdsat = abs(@m{i}[vdsat])
let m{i}_vgs = abs(@m{i}[vgs])
let m{i}_vth = abs(@m{i}[vth])
let m{i}_gm = @m{i}[gm]
let m{i}_gds = @m{i}[gds]
let m{i}_marg = m{i}_vds - m{i}_vdsat
print m{i}_id m{i}_vds m{i}_vdsat m{i}_vgs m{i}_vth m{i}_gm m{i}_gds m{i}_marg""" for i in range(1, 9))

AC = """ac dec 100 1 10g
let gain = v(out)/2
let gdb = db(gain)
let ph = 180/pi*cph(gain)
meas ac A0 find gdb at=10
meas ac ph0 find ph at=10
let g3 = A0-3
meas ac f3db when gdb=g3
meas ac fu when gdb=0
meas ac phu find ph when gdb=0
"""


def op(d, vdc=1.5):
    out = run(netlist(d, vdc, OP))
    r = dict(vout=grab(out, "v(out)"), vx=grab(out, "v(x)"), pd=grab(out, "pd"))
    for i in range(1, 9):
        for q in ("id", "vds", "vdsat", "vgs", "vth", "gm", "gds", "marg"):
            r[f"m{i}_{q}"] = grab(out, f"m{i}_{q}")
    return r


def ac(d, vdc=1.5):
    out = run(netlist(d, vdc, AC))
    A0dB = grab(out, "a0")
    return dict(A0dB=A0dB, A0=10 ** (A0dB / 20), f3db=grab(out, "f3db"), fu=grab(out, "fu"),
                PM=180 - (grab(out, "ph0") - grab(out, "phu")))


def center_w7(d, target=1.3, lo=None, hi=None, it=12):
    """Bisect W7 so Vout(DC) = target at Vdc = 1.5 V (removes systematic offset)."""
    lo = lo if lo is not None else 0.3 * d["W7"]
    hi = hi if hi is not None else 3.0 * d["W7"]
    for _ in range(it):
        mid = 0.5 * (lo + hi)
        v = op(dict(d, W7=mid))["vout"]
        if v > target:   # stronger M7 pulls Vout down
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi)


def area(d):
    return (2 * d["W1"] + 2 * d["W3"] + d["W5"] + d["W6"] + d["W7"] + d["W8"]) * 0.25


def evaluate(d):
    o = op(d)
    a = ac(d)
    fom = a["A0"] * (a["f3db"] / 1e3) / (area(d) * o["pd"] * 1e3)
    return dict(**a, vout=o["vout"], pd=o["pd"], area=area(d), FoM=fom,
                minmarg=min(o[f"m{i}_marg"] for i in range(1, 9)))


if __name__ == "__main__":
    import time
    d = dict(Ib=10, W8=0.5, W5=0.75, W1=1.0, W3=0.75, W6=6.0, W7=3.0, Cc=0.3)
    t = time.time(); print(evaluate(d)); print("t =", time.time() - t)
