"""Model sanity vs drawn W: ID at fixed bias must fall monotonically as W shrinks (else non-physical narrow-width region)."""
import subprocess, os, re, sys
from ev3 import MOD, fet, ENV
def ids(model, w, vgs, vds):
    if model == "NMOS25":
        net = f"Vg g 0 {vgs}\nVd d 0 {vds}\n" + fet("M1", "d", "g", "0", "0", model, w)
    else:
        net = f"Vs s 0 2.5\nVg g 0 {2.5-vgs}\nVd d 0 {2.5-vds}\n" + fet("M1", "d", "g", "s", "s", model, w)
    txt = f".include {MOD}\n{net}\n.control\nop\nlet i=abs(@m1[id])\nlet vt=@m1[vth]\necho R $&i $&vt\n.endc\n.end\n"
    open("/dev/shm/w.cir", "w").write(txt)
    o = subprocess.run(["ngspice", "-b", "/dev/shm/w.cir"], capture_output=True, text=True, env=ENV).stdout
    return [float(x) for x in re.search(r"^R (.*)$", o, re.M).group(1).split()]
if __name__ == "__main__":
    for model, vgs in (("NMOS25", 0.6), ("NMOS25", 0.8), ("PMOS25", 0.8), ("PMOS25", 1.0)):
        print(model, "Vgs", vgs)
        for w in (0.20, 0.225, 0.25, 0.2625, 0.275, 0.30, 0.35, 0.40, 0.50, 1.0):
            i, vt = ids(model, w, vgs, 1.0)
            print(f"   W={w:6.4f}  ID={i*1e6:9.4f} uA  ID/W={i*1e6/w:8.3f} uA/um  Vth={vt:.4f}")
