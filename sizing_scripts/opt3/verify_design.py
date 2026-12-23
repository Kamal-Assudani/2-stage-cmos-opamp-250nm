"""Independent re-verification of Design D against every Project.pdf requirement (all values fixed, no solving)."""
import re, math
from ev3 import core, MOD, _run, _nums
import os, json
_X = json.loads(os.environ["DESIGN"])      # {"Ib","W8","W5","W1","W3","W6","W7","Cc","Vdc"}
D = {k: _X[k] for k in ("Ib", "W8", "W5", "W1", "W3", "W6")}
W7, CC, VDC = _X["W7"], _X["Cc"], _X["Vdc"]
WFLOOR = float(os.environ.get("WFLOOR", "0.35"))
PMG = float(os.environ.get("PMG", "60.5"))
NAMES = ["Mn1(M1)", "Mn2(M2)", "Mp1(M3)", "Mp2(M4)", "Mn3(M5)", "Mp3(M6)", "Mn5(M7)", "Mn4(M8)"]
W = [D["W1"], D["W1"], D["W3"], D["W3"], D["W5"], D["W6"], W7, D["W8"]]

def opblock(tag):
    s = []
    for i in range(1, 9):
        s.append(f"let a{i} = @m{i}[id]\nlet b{i} = @m{i}[vgs]\nlet c{i} = @m{i}[vth]\nlet e{i} = @m{i}[vds]\nlet f{i} = @m{i}[vdsat]\nlet g{i} = @m{i}[gm]\nlet h{i} = @m{i}[gds]")
        s.append(f"echo {tag}{i} $&a{i} $&b{i} $&c{i} $&e{i} $&f{i} $&g{i} $&h{i}")
    return "\n".join(s)

def fig2(vdc, extra=""):
    return f"""* verify D
.include {MOD}
.options numdgt=10
{core(D, W7, CC, 'in1', 'in2')}
Vdc cm 0 {vdc}
Vac in1 cm dc 0 ac 1 sin(0 2m 1k)
E1 in2 cm in1 cm -1
.control
set noaskquit
op
let pd = -2.5*i(VDD)
let vo = v(out)
echo OPG $&pd $&vo
{opblock('DEV')}
ac dec 100 1 10g
let gdb = db(v(out)/2)
let ph = 180/pi*cph(v(out)/2)
meas ac A0dB find gdb at=10
meas ac ph0 find ph at=10
let g3 = A0dB - 3
meas ac f3db when gdb=g3
meas ac fu when gdb=0
meas ac phu find ph when gdb=0
echo AC $&A0dB $&ph0 $&f3db $&fu $&phu
{extra}
.endc
.end
"""

def parse_dev(out):
    rows = []
    for i in range(1, 9):
        a, vgs, vth, vds, vdsat, gm, gds = _nums(out, f"DEV{i}")
        rows.append(dict(id=abs(a), vgs=vgs, vth=vth, vov=vgs - vth, vds=vds, vdsat=vdsat, marg=abs(vds) - abs(vdsat), gm=gm, gds=gds))
    return rows

ok_all = True
def chk(name, cond, val):
    global ok_all
    ok_all &= bool(cond)
    print(f"  [{'PASS' if cond else 'FAIL'}] {name}: {val}")

# ---- nominal: OP + AC + transient (two time steps) + DC sweep
extra = """tran 1u 5m 0 1u
meas tran vmax max v(out) from=3m to=5m
meas tran vmin min v(out) from=3m to=5m
meas tran i1max max v(in1) from=3m to=5m
meas tran i1min min v(in1) from=3m to=5m
meas tran i2max max v(in2) from=3m to=5m
echo TRAN $&vmax $&vmin $&i1max $&i1min $&i2max
tran 0.2u 5m 0 0.2u
meas tran wmax max v(out) from=3m to=5m
meas tran wmin min v(out) from=3m to=5m
echo TRAN2 $&wmax $&wmin
dc Vac -0.012 0.012 0.000001
meas dc vomax max v(out)
meas dc vomin min v(out)
meas dc a079 when v(out)=0.79
meas dc a081 when v(out)=0.81
meas dc a129 when v(out)=1.29
meas dc a131 when v(out)=1.31
meas dc a179 when v(out)=1.79
meas dc a181 when v(out)=1.81
meas dc x08 when v(out)=0.8
meas dc x18 when v(out)=1.8
let d08 = 1e6*(a081-a079)
let d13 = 1e6*(a131-a129)
let d18 = 1e6*(a181-a179)
echo DCS $&vomax $&vomin $&d08 $&d13 $&d18 $&x08 $&x18
"""
# (importing this module also runs the full verification once)
out = _run(fig2(VDC, extra), 60)
pd, vo = _nums(out, "OPG"); A0dB, ph0, f3, fu, phu = _nums(out, "AC")
dev = parse_dev(out)
vmax, vmin, i1max, i1min, i2max = _nums(out, "TRAN"); wmax, wmin = _nums(out, "TRAN2")
vomax, vomin, d08, d13, d18, x08, x18 = _nums(out, "DCS")
A0 = 10 ** (A0dB / 20); PM = 180 - (ph0 - phu)
area = sum(w * 0.25 for w in W)
print(f"Design: Ib={D['Ib']}u Mn1=Mn2={D['W1']}u Mp1=Mp2={D['W3']}u Mn3={D['W5']}u Mp3={D['W6']}u Mn5={W7}u Mn4={D['W8']}u Cc={CC*1000:.0f}f CL=1p Vin,dc={VDC}")
print(f"\nOperating point at Vin,dc = {VDC} V (Vac = 0):")
print(f"  {'device':9s} {'W(um)':>6s} {'ID(uA)':>8s} {'|Vgs|':>7s} {'Vth':>7s} {'Vov':>7s} {'|Vds|':>7s} {'Vdsat':>7s} {'margin':>7s} {'gm(uS)':>8s}")
for n, w, r in zip(NAMES, W, dev):
    print(f"  {n:9s} {w:6.2f} {r['id']*1e6:8.3f} {abs(r['vgs']):7.4f} {abs(r['vth']):7.4f} {r['vov']:7.4f} {abs(r['vds']):7.4f} {abs(r['vdsat']):7.4f} {r['marg']:7.4f} {r['gm']*1e6:8.2f}")
print(f"\nProject.pdf requirements (nominal, Vin,dc = {VDC} V):")
chk("L = 0.25 um for all transistors", all("L=0.25u" in l for l in core(D, W7, CC, 'a', 'b').splitlines() if l.startswith("M")), "netlist")
chk(f"All fw >= {WFLOOR} um", min(W) >= WFLOOR - 1e-9, f"min fw {min(W)} um")
chk("VDD = 2.5 V", "VDD vdd 0 2.5" in core(D, W7, CC, 'a', 'b'), "2.5 V")
chk("CL = 1 pF", "CL out 0 1p" in core(D, W7, CC, 'a', 'b'), "1 pF")
chk("Voltage gain >= 20 dB", A0dB >= 20, f"{A0dB:.4f} dB = {A0:.3f} V/V")
chk("f3dB >= 100 kHz", f3 >= 100e3, f"{f3/1e3:.3f} kHz")
chk("Phase margin >= 60 deg", PM >= 60, f"{PM:.3f} deg (fu = {fu/1e6:.3f} MHz)")
chk("Pdiss <= 2 mW", pd <= 2e-3, f"{pd*1e3:.5f} mW")
chk("All transistors saturated (|Vds| > |Vdsat|)", min(r["marg"] for r in dev) > 0, f"min margin {min(r['marg'] for r in dev):.4f} V")
chk("All transistors above threshold (Vov > 0)", min(r["vov"] for r in dev) > 0, f"min Vov {min(r['vov'] for r in dev):.4f} V")
chk("Input per Fig.2: Vin1/Vin2 = Vin,dc +- 2 mV, antiphase", abs(i1max - VDC - 0.002) < 1e-5 and abs(i1min - VDC + 0.002) < 1e-5 and abs(i2max - VDC - 0.002) < 1e-5, f"Vin1 {i1min:.5f}..{i1max:.5f} V, Vin2 max {i2max:.5f} V")
chk("2 mV transient output inside 0.8-1.8 V (1u step)", vmin >= 0.8 and vmax <= 1.8, f"{vmin:.4f} .. {vmax:.4f} V")
chk("2 mV transient output inside 0.8-1.8 V (0.2u step)", wmin >= 0.8 and wmax <= 1.8, f"{wmin:.4f} .. {wmax:.4f} V")
g08, g13, g18 = (0.02 / (2 * abs(x) * 1e-6) for x in (d08, d13, d18))
chk("Vout range 0.8-1.8 V reached in DC sweep", vomin < 0.8 and vomax > 1.8, f"sweep Vout {vomin:.3f} .. {vomax:.3f} V; Vout=0.8 at Vin_AC={x08*1e3:.4f} mV, 1.8 at {x18*1e3:.4f} mV")
chk("Gain >= 20 dB at Vout = 0.8 / 1.3 / 1.8 V (DC sweep)", min(g08, g13, g18) >= 10, f"{g08:.2f} / {g13:.2f} / {g18:.2f} V/V")

# ---- ICMR: Vin,dc 1.2 .. 1.8 in 0.05 V steps: saturation, Vov, gain, PM
print("\nICMR sweep (Vac = 0, AC gain and PM at each common-mode level):")
icmr_ok = True
pms = []
for k in range(25):
    v = round(1.2 + 0.025 * k, 3)
    o = _run(fig2(v), 30)
    p2, vo2 = _nums(o, "OPG"); a = _nums(o, "AC"); dv = parse_dev(o)
    m = min(r["marg"] for r in dv); ov = min(r["vov"] for r in dv); worst = NAMES[min(range(8), key=lambda i: dv[i]["marg"])]
    pm = 180 - (a[1] - a[4])
    good = m > 0 and ov > 0 and a[0] >= 20 and pm >= 60
    pms.append(pm)
    icmr_ok &= good
    print(f"  Vin,dc={v:.2f}: Vout={vo2:.4f} min sat margin {m:.4f} V ({worst}) min Vov {ov:.4f} A0={a[0]:.3f} dB f3={a[2]/1e3:.2f} kHz PM={pm:.2f} {'ok' if good else 'FAIL'}")
chk("ICMR 1.2-1.8 V: all saturated, above Vth, gain >= 20 dB, PM >= 60 at every step", icmr_ok, f"25 points, min PM {min(pms):.3f} deg")
chk(f"Guard: PM >= {PMG} deg over the whole ICMR", min(pms) >= PMG, f"{min(pms):.3f} deg")

# ---- slew rate in unity-gain buffer
sr = f"""* buffer
.include {MOD}
{core(D, W7, CC, 'out', 'inp')}
Vin inp 0 pulse(1.2 1.8 1u 1n 1n 1.999u 4u)
.control
set noaskquit
tran 0.1n 5u 0 0.1n
meas tran t10r when v(out)=1.26 rise=1
meas tran t90r when v(out)=1.74 rise=1
meas tran t90f when v(out)=1.74 fall=1
meas tran t10f when v(out)=1.26 fall=1
let trr = 1e12*(t90r-t10r)
let tff = 1e12*(t10f-t90f)
echo SR $&trr $&tff
.endc
.end
"""
trr, tff = _nums(_run(sr, 60), "SR")
chk("Slew rate >= 1 V/us (buffer, 10-90 %)", min(0.48 / (trr * 1e-12), 0.48 / (tff * 1e-12)) >= 1e6, f"rise {0.48/(trr*1e-12)/1e6:.2f} V/us, fall {0.48/(tff*1e-12)/1e6:.2f} V/us")
fom = A0 * (f3 / 1e3) / (area * pd * 1e3)
print(f"\nArea = sum(W x L) = ({' + '.join(f'{w}' for w in W)}) x 0.25 = {area:.4f} um^2 (Cc not counted)")
print(f"FoM = {A0:.3f} x {f3/1e3:.3f} / ({area:.4f} x {pd*1e3:.5f}) = {fom:.1f}")
print(f"Vout(DC) at Vin,dc = {vo:.4f} V;  T-Spice expected vdb(Vout) @10 Hz = {A0dB+6.0206:.3f} dB")
print("\nOVERALL:", "ALL PROJECT.PDF REQUIREMENTS PASS" if ok_all else "SOME CHECK FAILED")
