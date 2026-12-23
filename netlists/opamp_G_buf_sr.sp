* SPICE export by:  S-Edit 2019.2.3
* Export time:      Thu Nov 12 08:41:54 2026
* Design path:      D:\EE633_ANALOG_DESIGN_COURSE\Project_Files_and_Report\lib.defs
* Library:          EE633_PROJECT
* Cell:             OP_AMP_buffer
* Testbench:        Spice
* View:             schematic
* Export as:        top-level cell
* Export mode:      hierarchical
* Exclude empty:    yes
* Exclude .model:   no
* Exclude .hdl:     no
* Exclude .end:     no
* Expand paths:     yes
* Wrap lines:       no
* Exclude simulator commands:  no
* Exclude global pins:         no
* Exclude instance locations:  no
* Control property name(s):    SPICE

********* Simulation Settings - General Section *********
.TEMP 27
.lib "C:/Users/kamal/Documents/TannerEDA/TannerTools_v2019.2/Process/Generic_250nm/Models/Generic_250nm.lib" TT

***** Top Level *****
MMn1 N_1 Vout N_2 Gnd NMOS25 w=350n l=250n m=1 ad=227.5f pd=2u as=227.5f ps=2u nrd=1.8571429 nrs=1.8571429 $ $x=3400 $y=4200 $w=400 $h=600
MMn2 N_4 N_5 N_2 Gnd NMOS25 w=350n l=250n m=1 ad=227.5f pd=2u as=227.5f ps=2u nrd=1.8571429 nrs=1.8571429 $ $x=5400 $y=4200 $w=400 $h=600 $m
MMn3 N_2 N_3 Gnd Gnd NMOS25 w=425n l=250n m=1 ad=276.25f pd=2.15u as=276.25f ps=2.15u nrd=1.5294118 nrs=1.5294118 $ $x=4300 $y=3000 $w=400 $h=600
MMn4 N_3 N_3 Gnd Gnd NMOS25 w=350n l=250n m=1 ad=227.5f pd=2u as=227.5f ps=2u nrd=1.8571429 nrs=1.8571429 $ $x=2700 $y=3000 $w=400 $h=600 $m
MMn5 Vout N_3 Gnd Gnd NMOS25 w=2.5u l=250n m=1 ad=1.625p pd=6.3u as=1.625p ps=6.3u nrd=260m nrs=260m $ $x=6700 $y=3000 $w=400 $h=600
MMp1 N_1 N_1 Vdd Vdd PMOS25 w=350n l=250n m=1 ad=227.5f pd=2u as=227.5f ps=2u nrd=1.8571429 nrs=1.8571429 $ $x=3800 $y=5600 $w=400 $h=600 $m
MMp2 N_4 N_1 Vdd Vdd PMOS25 w=350n l=250n m=1 ad=227.5f pd=2u as=227.5f ps=2u nrd=1.8571429 nrs=1.8571429 $ $x=5000 $y=5600 $w=400 $h=600
MMp3 Vout N_4 Vdd Vdd PMOS25 w=3.575u l=250n m=1 ad=2.32375p pd=8.45u as=2.32375p ps=8.45u nrd=181.81818m nrs=181.81818m $ $x=6700 $y=5600 $w=400 $h=600
CC1 N_4 Vout  341f $ $x=6300 $y=4900 $w=600 $h=400
CC2 Vout Gnd  1p $ $x=7600 $y=4100 $w=400 $h=600
VVin_step N_5 Gnd  PULSE(1.2 1.8 1u 1n 1n 1.999u 4u) $ $x=6000 $y=3900 $w=400 $h=600
II1 Vdd N_3  DC 20.4u $ $x=2500 $y=4700 $w=400 $h=600

********* Simulation Settings - Analysis Section *********

********* Simulation Settings - Additional SPICE Commands *********
VDD_src Vdd Gnd DC 2.5
.tran 0.1n 5u
.measure tran t10r when v(Vout)=1.26 rise=1
.measure tran t90r when v(Vout)=1.74 rise=1
.measure tran t90f when v(Vout)=1.74 fall=1
.measure tran t10f when v(Vout)=1.26 fall=1
.print tran v(Vout)
.print tran v(N_5)

.end

