* SPICE export by:  S-Edit 2019.2.3
* Export time:      Thu Nov 12 08:34:00 2026
* Design path:      D:\EE633_ANALOG_DESIGN_COURSE\Project_Files_and_Report\lib.defs
* Library:          EE633_PROJECT
* Cell:             OP_AMP_schematic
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
MMn1 N_1 Vin1 N_2 Gnd NMOS25 w=350n l=250n m=1 ad=227.5f pd=2u as=227.5f ps=2u nrd=1.8571429 nrs=1.8571429 $ $x=4600 $y=4700 $w=400 $h=600
MMn2 N_4 Vin2 N_2 Gnd NMOS25 w=350n l=250n m=1 ad=227.5f pd=2u as=227.5f ps=2u nrd=1.8571429 nrs=1.8571429 $ $x=6600 $y=4700 $w=400 $h=600 $m
MMn3 N_2 N_3 Gnd Gnd NMOS25 w=425n l=250n m=1 ad=276.25f pd=2.15u as=276.25f ps=2.15u nrd=1.5294118 nrs=1.5294118 $ $x=5500 $y=3500 $w=400 $h=600
MMn4 N_3 N_3 Gnd Gnd NMOS25 w=350n l=250n m=1 ad=227.5f pd=2u as=227.5f ps=2u nrd=1.8571429 nrs=1.8571429 $ $x=3900 $y=3500 $w=400 $h=600 $m
MMn5 Vout N_3 Gnd Gnd NMOS25 w=2.5u l=250n m=1 ad=1.625p pd=6.3u as=1.625p ps=6.3u nrd=260m nrs=260m $ $x=7900 $y=3500 $w=400 $h=600
MMp1 N_1 N_1 Vdd Vdd PMOS25 w=350n l=250n m=1 ad=227.5f pd=2u as=227.5f ps=2u nrd=1.8571429 nrs=1.8571429 $ $x=5000 $y=6100 $w=400 $h=600 $m
MMp2 N_4 N_1 Vdd Vdd PMOS25 w=350n l=250n m=1 ad=227.5f pd=2u as=227.5f ps=2u nrd=1.8571429 nrs=1.8571429 $ $x=6200 $y=6100 $w=400 $h=600
MMp3 Vout N_4 Vdd Vdd PMOS25 w=3.575u l=250n m=1 ad=2.32375p pd=8.45u as=2.32375p ps=8.45u nrd=181.81818m nrs=181.81818m $ $x=7900 $y=6100 $w=400 $h=600
CC1 N_4 Vout  341f $ $x=7500 $y=5400 $w=600 $h=400
CC2 Vout Gnd  1p $ $x=8800 $y=4600 $w=400 $h=600
VVin_DC N_5 Gnd  DC 1.8 $ $x=1400 $y=4200 $w=400 $h=600
VVin_AC Vin1 N_5   AC 1 0 SIN(0 2m 1k 0 0 0) $ $x=700 $y=5200 $w=400 $h=600
II1 Vdd N_3  DC 20.4u $ $x=3700 $y=5200 $w=400 $h=600
EE1 Vin2 N_5 Vin1 N_5  -1 $ $x=2200 $y=5200 $w=600 $h=600 $m

********* Simulation Settings - Analysis Section *********

********* Simulation Settings - Additional SPICE Commands *********
   VDD_src Vdd Gnd DC 2.5
   .dc VVin_AC -6m 6m 1u
   .measure dc vin1_at_08 find v(Vin1) when v(Vout)=0.8
   .measure dc vin1_at_18 find v(Vin1) when v(Vout)=1.8
   .measure dc a079 find v(Vin1) when v(Vout)=0.79
   .measure dc a081 find v(Vin1) when v(Vout)=0.81
   .measure dc a129 find v(Vin1) when v(Vout)=1.29
   .measure dc a131 find v(Vin1) when v(Vout)=1.31
   .measure dc a179 find v(Vin1) when v(Vout)=1.79
   .measure dc a181 find v(Vin1) when v(Vout)=1.81
   .print dc v(Vout)

.end

