"""
EE 632 two-stage op amp -- evaluator v5 (= v4 with reduced guard band, design decision 12-Nov 00:31; Project.pdf limits unchanged)
EE 632 two-stage op amp -- evaluator v4 (= v3 + fw >= 0.35 um for ALL devices + PM >= target at every Vin,dc in 1.2..1.8 V)
EE 632 two-stage op amp -- evaluator v3 for the extended FoM sweep (11/12-Nov-2026).
Same model (../gen250_tt.mod = Generic_250nm.lib TT, BSIM3v3.3) and PDK parasitic formulas as opt2/ev.py.

Free variables  d: Ib (uA), W8, W5, W1 (=W2), W3 (=W4), W6 (um), Vdc (V)
Solved per design (inside one ngspice run):
  W7 : bisection so that the 2 mV-input output endpoints are centred in the window:
       (Vout(Vac=+2mV) + Vout(Vac=-2mV))/2 = VCEN  (quasi-static; validated against the 5 ms transient)
  Cc : smallest Cc (log scan x1.25 from 0.02 pF, then 9 bisection steps) giving PM >= PM_TGT
Fixed by Project.pdf: L = 0.25 um, VDD = 2.5 V, CL = 1 pF, Vin,ac = 2 mV @ 1 kHz (Fig. 2 drive).
Guard band (set 11-Nov-2026 22:04): see GUARD.
"""
import subprocess, os, re, tempfile, math

ENV = dict(os.environ, OMP_WAIT_POLICY="PASSIVE")
MOD = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "gen250_tt.mod"))
WMIN = 0.35
VAC = 0.002
VCEN = 1.30                       # centre of [0.81, 1.79]
PM_TGT = 60.35                     # 0.1 deg above guard, to survive rounding
GUARD = dict(sat=0.02, A0dB=20.25, f3db=100.5e3, PM=60.25, vlo=0.805, vhi=1.795, gain_end_dB=20.25,
             SR=1.05e6, pd=2e-3, wmin=WMIN, vdc=(1.2, 1.8))


def fet(name, d, g, s, b, model, w):
    return (f"{name} {d} {g} {s} {b} {model} W={w}u L=0.25u AS={w*0.65:.6g}p AD={w*0.65:.6g}p "
            f"PS={2*w+1.3:.6g}u PD={2*w+1.3:.6g}u NRD={0.65/w:.6g} NRS={0.65/w:.6g}")


def core(d, w7, cc, in1, in2):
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
        f"Cc x out {cc}p",
        "CL out 0 1p",
        "VDD vdd 0 2.5"])


def alter_w7(var):
    return (f"alter @m7[w] = {var}*1e-6\n"
            f"alter @m7[as] = {var}*0.65e-12\nalter @m7[ad] = {var}*0.65e-12\n"
            f"alter @m7[ps] = (2*{var}+1.3)*1e-6\nalter @m7[pd] = (2*{var}+1.3)*1e-6\n"
            f"alter @m7[nrs] = 0.65/{var}\nalter @m7[nrd] = 0.65/{var}\n")


MARG = "\n".join(f"let mg{i} = abs(@m{i}[vds]) - abs(@m{i}[vdsat])" for i in range(1, 9))
PMARG = lambda tag: f"echo {tag} " + " ".join(f"$&mg{i}" for i in range(1, 9))


def fig2_netlist(d, full=False, w7fix=None, ccfix=None, ccbis=9, dcstep=None, w7it=17):
    if w7fix is None:
        w7blk = f"""set lo = {WMIN}
set hi = 80
repeat {w7it}
  let mid = sqrt($lo*$hi)
  set mids = "$&mid"
{alter_w7('$mids')}
  alter Vac dc = {VAC}
  op
  let va = v(out)
  set vas = "$&va"
  alter Vac dc = {-VAC}
  op
  let vb = v(out)
  let vm = ($vas + vb)/2
  if vm > {VCEN}
    set lo = "$mids"
  else
    set hi = "$mids"
  end
end
let w7f = sqrt($lo*$hi)
set w7s = "$&w7f"
{alter_w7('$w7s')}
"""
    else:
        w7blk = f"set w7s = {w7fix}\n{alter_w7('$w7s')}\n"
    acm = """  let gdb = db(v(out)/2)
  let ph = 180/pi*cph(v(out)/2)
  meas ac ph0 find ph at=10
  meas ac phu find ph when gdb=0
  let pm = 180 - (ph0 - phu)
"""
    if ccfix is None:
        cms = " ".join(f"{v:.2f}" for v in (1.2, 1.3, 1.4, 1.5, 1.6, 1.7, 1.8)) + f" {d['Vdc']}"
        ccblk = f"""set ccl = 0.016
set cct = 0.02
set ccbad = 0
foreach vcm {cms}
  alter Vdc dc = $vcm
  set ccok = 0
  set nsc = 0
  repeat 30
    alter Cc = $cct*1e-12
    ac dec 25 1 10g
{acm}    if pm >= {PM_TGT}
      set ccok = 1
      break
    end
    set ccl = "$cct"
    let nx = $cct*1.25
    set cct = "$&nx"
    let nsc2 = $nsc + 1
    set nsc = "$&nsc2"
  end
  if $ccok = 0
    set ccbad = 1
  end
  if $ccok = 1
    if $nsc > 0
      set cch = "$cct"
      repeat {ccbis}
        let cm = sqrt($ccl*$cch)
        set cms = "$&cm"
        alter Cc = $cms*1e-12
        ac dec 25 1 10g
{acm}        if pm >= {PM_TGT}
          set cch = "$cms"
        else
          set ccl = "$cms"
        end
      end
      set cct = "$cch"
    end
  end
end
alter Vdc dc = {d['Vdc']}
alter Cc = $cct*1e-12
set ccs = "$cct"
if $ccbad = 1
  set ccs = 99
end
"""
    else:
        ccblk = f"alter Cc = {ccfix}*1e-12\nset ccs = {ccfix}\n"
    tail = ""
    if full:
        tail = """tran 1u 5m 0 1u
meas tran vmax max v(out) from=3m to=5m
meas tran vmin min v(out) from=3m to=5m
echo TRAN $&vmax $&vmin
"""
    return f"""* fig2 testbench v3
.include {MOD}
.options numdgt=10
{core(d, 1.0, 0.3, 'in1', 'in2')}
Vdc cm 0 {d['Vdc']}
Vac in1 cm dc 0 ac 1 sin(0 {VAC} 1k)
E1 in2 cm in1 cm -1
.control
set noaskquit
{w7blk}
alter Vac dc = {VAC}
op
let vp = v(out)
set vps = "$&vp"
alter Vac dc = {-VAC}
op
let vn = v(out)
echo EP $vps $&vn
alter Vac dc = 0
op
{MARG}
let pd = -2.5*i(VDD)
let vo = v(out)
let i5 = @m5[id]
let i7 = @m7[id]
echo OP $w7s $&vo $&pd $&i5 $&i7
let ic1 = abs(@m1[id])
let ic2 = abs(@m2[id])
let ic3 = abs(@m3[id])
let ic4 = abs(@m4[id])
let ic5 = abs(@m5[id])
let ic6 = abs(@m6[id])
let ic7 = abs(@m7[id])
let ic8 = abs(@m8[id])
let b1g = @m1[vgs]
let b1d = @m1[vds]
let b1b = @m1[vbs]
echo IDS $&ic1 $&ic2 $&ic3 $&ic4 $&ic5 $&ic6 $&ic7 $&ic8
echo BIAS1 $&b1g $&b1d $&b1b
let b2g = @m2[vgs]
let b2d = @m2[vds]
let b2b = @m2[vbs]
echo BIAS2 $&b2g $&b2d $&b2b
let b3g = @m3[vgs]
let b3d = @m3[vds]
let b3b = @m3[vbs]
echo BIAS3 $&b3g $&b3d $&b3b
let b4g = @m4[vgs]
let b4d = @m4[vds]
let b4b = @m4[vbs]
echo BIAS4 $&b4g $&b4d $&b4b
let b5g = @m5[vgs]
let b5d = @m5[vds]
let b5b = @m5[vbs]
echo BIAS5 $&b5g $&b5d $&b5b
let b6g = @m6[vgs]
let b6d = @m6[vds]
let b6b = @m6[vbs]
echo BIAS6 $&b6g $&b6d $&b6b
let b7g = @m7[vgs]
let b7d = @m7[vds]
let b7b = @m7[vbs]
echo BIAS7 $&b7g $&b7d $&b7b
let b8g = @m8[vgs]
let b8d = @m8[vds]
let b8b = @m8[vbs]
echo BIAS8 $&b8g $&b8d $&b8b
{PMARG('MG0')}
alter Vdc dc = 1.2
op
{MARG}
{PMARG('MG12')}
alter Vdc dc = 1.8
op
{MARG}
{PMARG('MG18')}
alter Vdc dc = {d['Vdc']}
{ccblk}
echo CC $ccs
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
dc Vac -0.012 0.012 {dcstep or (0.000002 if full else 0.00002)}
meas dc a079 when v(out)=0.79
meas dc a081 when v(out)=0.81
meas dc a179 when v(out)=1.79
meas dc a181 when v(out)=1.81
let d08 = 1e6*(a081 - a079)
let d18 = 1e6*(a181 - a179)
echo DCS $&d08 $&d18
{tail}
.endc
.end
"""


def buf_netlist(d, w7, cc):
    return f"""* buffer slew testbench
.include {MOD}
{core(d, w7, cc, 'out', 'inp')}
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


def _run(text, timeout):
    with tempfile.NamedTemporaryFile("w", suffix=".cir", delete=False, dir="/dev/shm") as f:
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


def eval_fig2(d, full=False, w7fix=None, ccfix=None, timeout=None, **kw):
    out = _run(fig2_netlist(d, full, w7fix, ccfix, **kw), timeout or (40 if full else 15))
    r = dict(ok=False)
    try:
        ep = _nums(out, "EP"); op = _nums(out, "OP"); cc = _nums(out, "CC"); ac = _nums(out, "AC")
        m0, m12, m18 = _nums(out, "MG0"), _nums(out, "MG12"), _nums(out, "MG18")
        if not (ep and op and cc and m0 and m12 and m18):
            r["err"] = "sim-op"; return r
        r.update(W7=op[0], vout=op[1], pd=op[2], I5=op[3], I7=op[4], Cc=cc[0],
                 vmax_dc=max(ep), vmin_dc=min(ep), m0=min(m0), m12=min(m12), m18=min(m18),
                 mg0=m0, mg12=m12, mg18=m18, area=area(d, op[0]))
        if cc[0] > 90:
            r["err"] = "noCc"; return r
        if not ac:
            r["err"] = "sim-ac"; return r
        A0dB, ph0, f3, fu, phu = ac
        r.update(A0dB=A0dB, A0=10 ** (A0dB / 20), f3db=f3, fu=fu, PM=180 - (ph0 - phu))
        r["FoM"] = r["A0"] * (f3 / 1e3) / (r["area"] * r["pd"] * 1e3)
        ds = _nums(out, "DCS")
        r["g08"] = 0.02 / (2 * abs(ds[0]) * 1e-6) if ds and ds[0] else 1e-9
        r["g18"] = 0.02 / (2 * abs(ds[1]) * 1e-6) if ds and ds[1] else 1e-9
        r["ids"] = _nums(out, "IDS")
        r["bias"] = [_nums(out, f"BIAS{i}") for i in range(1, 9)]
        r["SRest"] = min(r["I5"] / (r["Cc"] * 1e-12), r["I7"] / ((r["Cc"] + 1.0) * 1e-12))
        if full:
            tr = _nums(out, "TRAN")
            if not (tr and len(tr) == 2):
                r["err"] = "tran"; return r
            r["vmax"], r["vmin"] = tr
        r["ok"] = True
    except Exception as e:
        r["err"] = repr(e)
    return r


ART_RATIO = 0.99   # a 5 % narrower device must carry at least 1 % less current at the same bias


def widths(d, w7):
    return [d["W1"], d["W1"], d["W3"], d["W3"], d["W5"], d["W6"], w7, d["W8"]]


def artifact(r, d):
    """ID(0.95 W)/ID(W) for M1..M8 at their own operating-point bias (Vgs, Vds, Vbs held fixed)."""
    ws = widths(d, r["W7"]); lines = []
    for i in range(8):
        vg, vd, vb = r["bias"][i]
        mdl = "PMOS25" if i in (2, 3, 5) else "NMOS25"
        if mdl == "PMOS25":            # ngspice reports PMOS vgs/vds/vbs type-normalised (positive); undo for the netlist
            vg, vd, vb = -vg, -vd, -vb
        lines += [f"Vg{i} g{i} 0 {vg}", f"Vd{i} d{i} 0 {vd}", f"Vb{i} b{i} 0 {vb}",
                  fet(f"MA{i}", f"d{i}", f"g{i}", "0", f"b{i}", mdl, ws[i]),
                  f"Vx{i} d{i} e{i} 0", fet(f"MB{i}", f"e{i}", f"g{i}", "0", f"b{i}", mdl, ws[i] * 0.95)]
    ech = " ".join(f"$&ra{i}" for i in range(8))
    lets = "\n".join(f"let ra{i} = abs(@mb{i}[id])/abs(@ma{i}[id])" for i in range(8))
    lets += "\n" + "\n".join(f"let ia{i} = abs(@ma{i}[id])" for i in range(8))
    ech += " " + " ".join(f"$&ia{i}" for i in range(8))
    txt = f"* artifact\n.include {MOD}\n" + "\n".join(lines) + f"\n.control\nop\n{lets}\necho ART {ech}\n.endc\n.end\n"
    a = _nums(_run(txt, 15), "ART")
    if a is None or len(a) != 16:
        return None
    r["art_id"] = a[8:]
    return a[:8]


def eval_sr(d, w7, cc):
    s = _nums(_run(buf_netlist(d, w7, cc), 40), "SR")
    if not s or len(s) != 2 or min(s) <= 0:
        return dict(SRr=0.0, SRf=0.0)
    return dict(SRr=0.48 / (s[0] * 1e-12), SRf=0.48 / (s[1] * 1e-12))


def violations(r, d, g=GUARD, full=False):
    """Normalised constraint violations (0 = satisfied). Used both as a hard check and as a penalty."""
    v = {}
    if not r.get("ok"):
        return {"sim": 1.0}
    v["w7lo"] = max(0, (g["wmin"] * 1.001 - r["W7"]) / g["wmin"])
    v["w7hi"] = max(0, (r["W7"] - 79) / 79)
    v["sat"] = max(0, (g["sat"] - min(r["m0"], r["m12"], r["m18"])) / 0.1)
    v["A0lo"] = max(0, (g["A0dB"] - r["A0dB"]) / 3)
    v["f3"] = max(0, math.log(g["f3db"] / r["f3db"]))
    v["PM"] = max(0, (g["PM"] - r["PM"]) / 2)
    v["pd"] = max(0, (r["pd"] - g["pd"]) / g["pd"])
    vmax = r["vmax"] if full else r["vmax_dc"]
    vmin = r["vmin"] if full else r["vmin_dc"]
    v["win"] = max(0, (vmax - g["vhi"]) / 0.05) + max(0, (g["vlo"] - vmin) / 0.05)
    ge = 10 ** (g["gain_end_dB"] / 20)
    v["gend"] = max(0, math.log(ge / max(r["g08"], 1e-9))) + max(0, math.log(ge / max(r["g18"], 1e-9)))
    if full:
        v["SR"] = max(0, math.log(g["SR"] / max(min(r.get("SRr", 0), r.get("SRf", 0)), 1.0)))
    else:
        v["SR"] = max(0, math.log(1.5 * g["SR"] / max(r["SRest"], 1.0)))
    v["wmin"] = max(0, (g["wmin"] - min(d["W1"], d["W3"], d["W5"], d["W6"], d["W8"])) / g["wmin"])
    v["vdc"] = max(0, g["vdc"][0] - d["Vdc"]) + max(0, d["Vdc"] - g["vdc"][1])
    art = r.get("art")
    v["art"] = 1.0 if art is None else sum(max(0, (a - ART_RATIO) / 0.01) for a in art)
    return v


def full_eval(d, w7fix=None, ccfix=None):
    r = eval_fig2(d, full=True, w7fix=w7fix, ccfix=ccfix)
    if r.get("ok"):
        r.update(eval_sr(d, r["W7"], r["Cc"]))
        r["art"] = artifact(r, d)
    v = violations(r, d, full=True)
    r["viol"] = {k: x for k, x in v.items() if x > 0}
    r["feas"] = bool(r.get("ok")) and not r["viol"]
    return r
