"""
EE 632 two-stage op amp -- single-call evaluator for the FoM optimisation.
Model: Generic_250nm.lib TT (NMOS25/PMOS25, BSIM3v3.3), extracted verbatim to ../gen250_tt.mod.
Parasitics: Generic_250nm PDK symbol formulas: ad=as=W*0.65u, pd=ps=2W+1.3u, nrd=nrs=0.65u/W.
Topology: Project.pdf Fig.1; input network Fig.2 (Vin1 = Vdc + vac, Vin2 = Vdc - vac).

Design vector d (widths in um, Ib in uA, Cc in pF):
  Ib, W8 (Mn4), W5 (Mn3), W1 (Mn1=Mn2), W3 (Mp1=Mp2), W6 (Mp3), Cc ; W7 (Mn5) is solved.

Call 1 (fig2): bisect W7 so Vout(DC)=vt at Vin,dc=1.5 V; OP (margins, power); AC (A0, f3dB, fu, PM);
                OP at Vin,dc=1.2 and 1.8 (ICMR margins); 2 mV/1 kHz transient (vmax, vmin);
                DC sweep of Vin_AC (gain at Vout = 0.8 and 1.8 by +-10 mV finite difference).
Call 2 (buffer): unity-gain buffer (Vout -> Mn1 gate), 1.2->1.8 V step, 10-90 % slew rate.
"""
import subprocess, os, re, tempfile, math
# ngspice is built with OpenMP; with the default spin-wait policy, two ngspice processes on 2 cores
# slow each other down ~100x (measured: 0.58 s alone vs 55 s for two in parallel). PASSIVE fixes it.
ENV = dict(os.environ, OMP_WAIT_POLICY="PASSIVE")

MOD = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "gen250_tt.mod"))
WMIN = 0.375          # um, chosen floor
GUARD = dict(sat=0.05, A0dB=21.0, f3db=105e3, PM=61.0, vlo=0.82, vhi=1.78, gain_end_dB=21.0, SR=2e6, pd=2e-3)


def fet(name, d, g, s, b, model, w):
    return (f"{name} {d} {g} {s} {b} {model} W={w}u L=0.25u AS={w*0.65:.6g}p AD={w*0.65:.6g}p "
            f"PS={2*w+1.3:.6g}u PD={2*w+1.3:.6g}u NRD={0.65/w:.6g} NRS={0.65/w:.6g}")


def core(d, w7, in1, in2):
    return "\n".join([
        f"Ib vdd nb {d['Ib']}u",
        fet("M8", "nb", "nb", "0", "0", "NMOS25", d["W8"]),
        fet("M5", "tail", "nb", "0", "0", "NMOS25", d["W5"]),
        fet("M1", "n1", in1, "tail", "0", "NMOS25", d["W1"]),
        fet("M2", "x", in2, "tail", "0", "NMOS25", d["W1"]),
        fet("M3", "n1", "n1", "vdd", "vdd", "PMOS25", d["W3"]),
        fet("M4", "x", "n1", "vdd", "vdd", "PMOS25", d["W3"]),
        fet("M6", "out", "x", "vdd", "vdd", "PMOS25", d["W6"]),
        fet("M7", "out", "nb", "0", "0", "NMOS25", w7),
        f"Cc x out {d['Cc']}p",
        "CL out 0 1p",
        "VDD vdd 0 2.5"])


def alter_w7(var):
    # keep the PDK parasitic formulas consistent while M7 width changes
    return (f"let w7u = {var}\n"
            "alter @m7[w] = w7u*1e-6\n"
            "alter @m7[as] = w7u*0.65e-12\nalter @m7[ad] = w7u*0.65e-12\n"
            "alter @m7[ps] = (2*w7u+1.3)*1e-6\nalter @m7[pd] = (2*w7u+1.3)*1e-6\n"
            "alter @m7[nrs] = 0.65/w7u\nalter @m7[nrd] = 0.65/w7u\n")


MARG = "\n".join(f"let mg{i} = abs(@m{i}[vds]) - abs(@m{i}[vdsat])" for i in range(1, 9))
PMARG = lambda tag: "print " + " ".join(f"mg{i}" for i in range(1, 9)) + f" > /dev/null\necho {tag} $&mg1 $&mg2 $&mg3 $&mg4 $&mg5 $&mg6 $&mg7 $&mg8"


def fig2_netlist(d, vt, full=True, w7fix=None):
    bis = ""
    if w7fix is None:
        bis = f"""set lo = {WMIN}
set hi = 80
let k = 0
while k < 14
  let mid = sqrt($lo*$hi)
{alter_w7('mid')}
  op
  let vo = v(out)
  if vo > {vt}
    set lo = "$&mid"
  else
    set hi = "$&mid"
  end
  let k = k + 1
end
let w7f = sqrt($lo*$hi)
{alter_w7('w7f')}
set w7s = "$&w7f"
"""
    else:
        bis = f"let w7f = {w7fix}\n{alter_w7('w7f')}\nset w7s = {w7fix}\n"
    tail = ""
    if full:
        tail = f"""tran 1u 5m 0 1u
meas tran vmax max v(out) from=3m to=5m
meas tran vmin min v(out) from=3m to=5m
echo TRAN $&vmax $&vmin
dc Vac -0.008 0.008 0.000002
meas dc a079 when v(out)=0.79
meas dc a081 when v(out)=0.81
meas dc a179 when v(out)=1.79
meas dc a181 when v(out)=1.81
let d08 = 1e6*(a081 - a079)
let d18 = 1e6*(a181 - a179)
echo DCS $&d08 $&d18
"""
    return f"""* fig2 testbench
.include {MOD}
.options numdgt=10
{core(d, 1.0, 'in1', 'in2')}
Vdc cm 0 1.5
Vac in1 cm dc 0 ac 1 sin(0 2m 1k)
E1 in2 cm in1 cm -1
.control
set noaskquit
{bis}
op
{MARG}
let pd = -2.5*i(VDD)
let vo = v(out)
echo OP15 $w7s $&vo $&pd
{PMARG('MG15')}
ac dec 50 1 10g
let gdb = db(v(out)/2)
let ph = 180/pi*cph(v(out)/2)
meas ac A0dB find gdb at=10
meas ac ph0 find ph at=10
let g3 = A0dB - 3
meas ac f3db when gdb=g3
meas ac fu when gdb=0
meas ac phu find ph when gdb=0
echo AC $&A0dB $&ph0 $&f3db $&fu $&phu
alter Vdc dc = 1.2
op
{MARG}
{PMARG('MG12')}
alter Vdc dc = 1.8
op
{MARG}
{PMARG('MG18')}
alter Vdc dc = 1.5
{tail}
.endc
.end
"""


def buf_netlist(d, w7):
    return f"""* buffer slew testbench
.include {MOD}
{core(d, w7, 'out', 'inp')}
Vin inp 0 pulse(1.2 1.8 1u 1n 1n 2u 4u)
.control
set noaskquit
tran 0.1n 3.3u 0 0.1n
meas tran t10r when v(out)=1.26 rise=1
meas tran t90r when v(out)=1.74 rise=1
meas tran t90f when v(out)=1.74 fall=1
meas tran t10f when v(out)=1.26 fall=1
let trr = 1e12*(t90r - t10r)
let tff = 1e12*(t10f - t90f)
echo SR $&trr $&tff
.endc
.end
"""


def _run(text, timeout=3):
    with tempfile.NamedTemporaryFile("w", suffix=".cir", delete=False) as f:
        f.write(text); fn = f.name
    try:
        out = subprocess.run(["ngspice", "-b", fn], capture_output=True, text=True, timeout=timeout, env=ENV).stdout
    except subprocess.TimeoutExpired:
        out = ""
    os.unlink(fn)
    return out


def _nums(out, tag):
    m = re.search(rf"^{tag} (.*)$", out, re.M)
    if not m:
        return None
    try:
        return [float(x) for x in m.group(1).split()]
    except ValueError:
        return None


def area(d, w7):
    return (2 * d["W1"] + 2 * d["W3"] + d["W5"] + d["W6"] + w7 + d["W8"]) * 0.25


def eval_fig2(d, vt=1.3, full=True, w7fix=None):
    out = _run(fig2_netlist(d, vt, full, w7fix), timeout=(30 if full else 3))
    r = dict(ok=False)
    try:
        return _parse(out, d, full, r)
    except Exception as e:
        r["err"] = repr(e); return r


def _parse(out, d, full, r):
    op15 = _nums(out, "OP15"); ac = _nums(out, "AC")
    m15, m12, m18 = _nums(out, "MG15"), _nums(out, "MG12"), _nums(out, "MG18")
    if not (op15 and ac and m15 and m12 and m18):
        r["err"] = "sim"; return r
    w7, vo, pd = op15
    A0dB, ph0, f3, fu, phu = ac
    r.update(W7=w7, vout=vo, pd=pd, A0dB=A0dB, A0=10 ** (A0dB / 20), f3db=f3, fu=fu, PM=180 - (ph0 - phu),
             m15=min(m15), m12=min(m12), m18=min(m18), area=area(d, w7))
    r["FoM"] = r["A0"] * (f3 / 1e3) / (r["area"] * pd * 1e3)
    if full:
        tr = _nums(out, "TRAN"); ds = _nums(out, "DCS")
        if not (tr and len(tr) == 2):
            r["err"] = "tran"; return r
        if not (ds and len(ds) == 2):
            ds = [0, 0]   # Vout never reached 0.8 or 1.8 V in the sweep -> range check fails
        r["vmax"], r["vmin"] = tr
        r["g08"] = 0.02 / (2 * abs(ds[0]) * 1e-6) if ds[0] else 1e-9
        r["g18"] = 0.02 / (2 * abs(ds[1]) * 1e-6) if ds[1] else 1e-9
    r["ok"] = True
    return r


def eval_sr(d, w7):
    out = _run(buf_netlist(d, w7), timeout=30)
    s = _nums(out, "SR")
    if not s or len(s) != 2 or min(s) <= 0:
        return None
    return dict(SRr=0.48 / (s[0] * 1e-12), SRf=0.48 / (s[1] * 1e-12))


def feasible_core(r, g=GUARD):
    """OP/AC/ICMR/power checks (no transient)."""
    return (r.get("ok") and r["W7"] >= WMIN * 1.0001 and r["W7"] < 79 and abs(r["vout"] - r.get("vt", r["vout"])) < 0.02
            and min(r["m15"], r["m12"], r["m18"]) >= g["sat"] and r["A0dB"] >= g["A0dB"] and r["f3db"] >= g["f3db"]
            and r["PM"] >= g["PM"] and r["pd"] <= g["pd"])


def full_eval(d, g=GUARD, do_sr=True):
    """All six constraint checks; Mn5 solved so the 2 mV sine is centred in [vlo, vhi]."""
    r = eval_fig2(d, vt=1.3, full=True)
    if not r.get("ok"):
        return r
    # re-centre: equalise top and bottom transient margins, then re-solve W7
    shift = ((g["vhi"] - r["vmax"]) - (r["vmin"] - g["vlo"])) / 2
    vt = min(max(1.3 + shift, 0.95), 1.65)
    r = eval_fig2(d, vt=vt, full=True)
    if not r.get("ok"):
        return r
    r["vt"] = vt
    if do_sr:
        s = eval_sr(d, r["W7"])
        r.update(s or dict(SRr=0, SRf=0))
    r["feas"] = bool(feasible_core(r, g) and r["vmax"] <= g["vhi"] and r["vmin"] >= g["vlo"]
                     and 20 * math.log10(r["g08"]) >= g["gain_end_dB"] and 20 * math.log10(r["g18"]) >= g["gain_end_dB"]
                     and (not do_sr or min(r["SRr"], r["SRf"]) >= g["SR"]))
    return r


if __name__ == "__main__":
    import time, json
    D = dict(Ib=40, W8=0.5, W5=0.75, W1=0.5, W3=0.5, W6=5, Cc=0.4)
    t = time.time(); r = eval_fig2(D, full=True, w7fix=3.6); print("fixed W7=3.6:", {k: (round(v, 6) if isinstance(v, float) else v) for k, v in r.items()}, round(time.time() - t, 2), "s")
    t = time.time(); s = eval_sr(D, 3.6); print("SR:", s, round(time.time() - t, 2), "s")
    t = time.time(); r = full_eval(D); print("full:", {k: (round(v, 5) if isinstance(v, float) else v) for k, v in r.items()}, round(time.time() - t, 2), "s")
