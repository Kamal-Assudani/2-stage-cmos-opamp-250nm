import time, json
from ev3 import eval_fig2, full_eval, fig2_netlist, _run
A=dict(Ib=40,W8=0.5,W5=0.75,W1=0.5,W3=0.5,W6=5,Vdc=1.5)
B=dict(Ib=38.1,W8=0.53,W5=0.71,W1=0.39,W3=0.62,W6=5,Vdc=1.5)
def show(t,r): print(t,{k:(round(v,5) if isinstance(v,float) else v) for k,v in r.items() if k not in('mg0','mg12','mg18')})
t=time.time(); r=full_eval(A,w7fix=3.6,ccfix=0.4); show("A fixed",r); print(time.time()-t)
t=time.time(); r=full_eval(B,w7fix=2.79,ccfix=0.313); show("B fixed",r); print(time.time()-t)
t=time.time(); r=eval_fig2(B); show("B solved cheap",r); print(time.time()-t)
t=time.time(); r=full_eval(B); show("B solved full",r); print(time.time()-t)
