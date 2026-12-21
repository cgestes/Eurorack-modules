#!/usr/bin/env python3
"""A2.4 calculation and SPICE regressions. Use Python 3 and ngspice. No device macro-models."""
from pathlib import Path
import math, itertools, re, subprocess, tempfile
assert __debug__
here=Path(__file__).resolve().parent
def run(stem):
    with tempfile.TemporaryDirectory() as td:
        s=subprocess.run(['ngspice','-b',str(here/(stem+'.cir'))],cwd=td,stderr=subprocess.STDOUT,stdout=subprocess.PIPE,text=True,check=True).stdout
    assert not re.search(r'failed|aborted|fatal|error:',s,re.I),s
    return {k:float(v)for k,v in re.findall(r'(?m)^([a-z][a-z_0-9]*)\s+=\s+([-+.\deE]+)',s)}
def rng(x,t=.001):
    return [x*(1-t),x*(1+t)]
def bounds(a):
    x=list(a)
    return min(x),max(x)
def show(label,s):
    print(label+'  '+s)

# 1. Audio chain AC response (1 kHz, 20 Hz, 20 kHz, and simple A10k -> OPA1688 -> 22R phones into 32R and 250R)
a=run('audio')
assert -0.40<a['unity_db']<-0.20 and a['bass_db']>a['unity_db']-0.05 and a['high_db']>a['unity_db']-0.20
assert -11.5<a['phones_db_32']<-10.5 and -7.6<a['phones_db_250']<-6.8 and a['phones_bass_32']>a['phones_db_32']-0.10
# Check OPA1688 current at 5 Vpk nominal mix & 22R / 0.5W resistor dissipation at +/-75 mA current limit
v_cw=1.0/(1.0+10e3/(10e3*100e3/(10e3+100e3)))
ipk_32_nom=(5.0*v_cw)/(32+22)
p_22r_lim=(0.075**2)*22.0
assert ipk_32_nom<0.050 and p_22r_lim<0.20,(ipk_32_nom,p_22r_lim)
show('Audio',f"1 kHz main {a['unity_db']:.3f} dB (20 Hz {a['bass_db']:.3f}, 20 kHz {a['high_db']:.3f}) into 100k. Phones {a['phones_db_32']:.3f} dB @ 32R (20 Hz {a['phones_bass_32']:.3f} dB, {ipk_32_nom*1e3:.1f} mA pk @ 5 Vpk) / {a['phones_db_250']:.3f} dB @ 250R at CW; 22R short @ 75 mA limit = {p_22r_lim*1e3:.0f} mW (< 500 mW).")

# 3. Channel single-gang B10k + 1k shunt CV taper (RV1..RV6, +5C direct -> G=2/3 summer)
v5=5.0
g_sum=2.0/3.0
ch_gains=[]
for pct in range(101):
    rot=pct/100
    if pct==0: v=v5
    elif pct==100: v=0.0
    else:
        rccw=10000*rot; rcw=10000*(1-rot)
        rbot=rcw*1000/(rcw+1000)
        v=v5*rbot/(rccw+rbot)
    ch_gains.append(-(v*g_sum)/0.033)
assert all(a<b for a,b in zip(ch_gains,ch_gains[1:]))
assert ch_gains[0]<-100 and -16<ch_gains[50]<-13 and -6<ch_gains[90]<-4.5 and abs(ch_gains[100])<0.001
show('Channel pot',', '.join(f"{n}% {ch_gains[n]:.2f} dB" for n in (0,25,50,75,90,100))+' / 101 monotonic electrical positions (single-gang B10k + 1k -> G=2/3)')

# 4. Asymmetric clickless mute slew (direct from 74HC14, 220n to +5C power-up mute) + decoupled fast B:CV path
m=run('mute')
for key,start,lo_ms,hi_ms in [('to_20',1,0.5,2.5),('to_3',1,2.0,6.0),('to_1',1,4.0,12.0),('close_20',51,2.5,5.0),('close_60',51,10.0,18.0)]:
    solo,linked=[1000*m[x+'_'+key]-start for x in ('bare','fit')]
    assert lo_ms<solo<hi_ms and lo_ms<linked<hi_ms and abs(solo-linked)<0.5,(key,solo,linked)
    show('TEMP '+key,f"solo {solo:.3f}, linked {linked:.3f}, difference {abs(solo-linked):.3f} ms")
for x in ('bare','fit'):
    assert m[x+'_idle']/.033<0.01
show('Nominal live CV bias',f"solo {m['bare_idle']/.033:.4f}, linked {m['fit_idle']/.033:.4f} dB attenuation, ideal amplifiers")
tau_pu=150e3*100e-9
pu_10=-v5*g_sum*(1-math.exp(-0.010/tau_pu))/0.033
pu_50=-v5*g_sum*(1-math.exp(-0.050/tau_pu))/0.033
assert pu_10<-45 and pu_50<-90
show('Power-up mute',f"220n debounce to +5C boots MUTE high at t=0 (150k/100n tau={tau_pu*1e3:.1f} ms): {pu_10:.1f} dB at 10 ms, {pu_50:.1f} dB at 50 ms")
fast_rise_us=(m['fast_rise']-0.020)*1e6
fast_fall_us=(m['fast_fall']-0.025)*1e6
assert 5<fast_rise_us<100 and 5<fast_fall_us<100,(fast_rise_us,fast_fall_us)
show('Fast B:CV path',f"0->90% rise {fast_rise_us:.1f} us, 100->10% fall {fast_fall_us:.1f} us (decoupled from clickless mute)")

# 5. TLV9064 (G=2.00) + SSI2164 stereo VCA tracking estimate & B:CV unpowered ESD clamp safety
max_ch_err=2.0*0.0016/0.033
typ_opamp_err=math.sqrt(2)*2.0*0.0003/0.033
typ_total_err=math.hypot(typ_opamp_err,0.07)
i_backpower=5.25/101e3
assert max_ch_err<0.10 and i_backpower<1e-4
show('TLV9064+SSI tracking',f"typical L/R mismatch ~{typ_total_err:.2f} dB (op-amp {typ_opamp_err:.3f} dB at G=2 + SSI2164 ~0.07 dB); op-amp worst-case {max_ch_err:.3f} dB; unpowered CV fault {i_backpower*1e6:.1f} uA (<< 10 mA ESD)")

# 5b. Two-pole op-amp phase margin & bandwidth check across all compensated stages (10 pF stray Cin, 75 deg intrinsic PM)
def stage_pm(gbw,rf,rg,cin_pf,cf_pf,pm_int=75.0):
    fp2=gbw*math.tan(math.radians(pm_int))
    ng=1.0+rf/rg; cin=cin_pf*1e-12; cf=cf_pf*1e-12
    def T(f):
        w=2*math.pi*f
        a=(gbw/(1j*f))/(1+1j*(f/fp2))
        beta=(1+1j*w*rf*cf)/(ng+1j*w*rf*(cf+cin))
        return a*beta
    l,h=math.log10(1e3),math.log10(1e8)
    for _ in range(80):
        mid=0.5*(l+h)
        if abs(T(10**mid))>1.0: l=mid
        else: h=mid
    fc=10**l
    pm=180.0+math.degrees(math.atan2(T(fc).imag,T(fc).real))
    f3db=1.0/(2*math.pi*rf*cf)
    return pm,f3db
pm_cases=[
    ('B-CV DL/DR 100k',10e6,100e3,100e3,10,10),
    ('B-CV PL 150k',10e6,150e3,100e3,10,10),
    ('B-CV PR 100k',10e6,100e3,50e3,10,10),
    ('B-SEND UP diff 47k',16e6,47e3,47e3,10,10),
    ('B-MIX MAIN diff 20k',16e6,20e3,20e3,10,10),
    ('Out inv 10k',16e6,10e3,10e3,10,22),
    ('B-MIX VC summer 10k',10e6,10e3,10e3,10,68),
    ('B-MIX in inv 68k',16e6,68e3,68e3,10,10),
]
pms=[stage_pm(*c[1:]) for c in pm_cases]
min_pm=min(x[0] for x in pms); min_bw=min(x[1] for x in pms)
assert min_pm>=75.0 and min_bw>=100e3,(pms)
show('Phase margin',f"all {len(pm_cases)} compensated gain stages pass (10 pF stray Cin, 75 deg intrinsic): min PM {min_pm:.1f} deg, min corner {min_bw/1e3:.1f} kHz")

# 6. Send pot midpoint loading (A10k into 47k)
def drop(f,pot,rs):
    return -20*math.log10(1+pot*f*(1-f)/rs)
assert all(drop(v,1e4,47000)==0 for v in (0,1))
show('Send taper',f"midpoint {drop(.5,10000,47000):.3f} dB nominal, {drop(.5,12000,46953):.3f} dB with +20% pot and -0.1% resistor")

# 7. Output short-circuit dissipation (470R 0.5W 1206 at +/-12.5V worst rail)
p_out_short=12.5**2/(470*0.99)
assert p_out_short<0.40
show('Output 470R short',f"worst sustained short at 12.5 V: {p_out_short*1e3:.1f} mW (< 500 mW 1206 rating, {12.5/465*1e3:.1f} mA)")

# 8. L78M05 preload & regulator (470R 0603)
assert 4.75/(470*1.01)>.009 and 5.25**2/(470*.99)<.065
show('Regulator',f"minimum preload {4750/(470*1.01):.2f} mA. Worst resistor dissipation {5250*5.25/(470*.99):.1f} mW (< 100 mW 0603)")

# 9. Idle LED offset corners (470k / 100k divider, TLV9064 +/-1.6 mV max Vos)
corners=list(itertools.product([4.75,5.25],rng(470e3,.01),rng(1e3,.01),rng(470e3,.01),rng(100e3,.01),[-.0016,.0016]))
thresholds=[]
for supply,pull,emitter,top,bot,offset in corners:
    margin=supply*emitter/(pull+emitter)-offset
    assert margin>.008
    thresholds.append(margin*(top+bot)/bot)
typ=5/471*(470+100)/100
assert .040<min(thresholds)<typ<max(thresholds)<.085
show('Level LED',f"{len(corners)} ideal idle corners pass (TLV9064 +/-1.6 mV Vos). Detector turn-on {typ*1e3:.1f} mV nominal, {min(thresholds)*1e3:.1f} to {max(thresholds)*1e3:.1f} mV across corners after diodes.")

# 10. Isolated peak warning (20k / 10k -> TRIP = 1.667 V -> ~9.9 V bus, ~1.5 dB below clip)
trip=5*10000/(20000+10000)*(470000+100000)/100000
release=math.log(2)*470000*47e-9
assert 9.4<trip<9.6 and .014<release<.017
show('Peak warning',f"{trip:.3f} V at PK (~9.9 V on bus with 4k7 isolation, ~1.5 dB below clip). Hold node reaches 50% in {1000*release:.2f} ms.")
pk=run('peak')
assert pk['low_level']>4.9 and max(pk['warning'],pk['positive'])<.1
assert min(pk['clear'],pk['final_clear'])>4.5
assert .010<pk['red_on']<.0115 and .030<pk['red_off']<.045
show('Peak pulses',f"5 V stays green. Both signs of 10.5 V assert red and recover. First red interval {pk['red_on']*1000:.2f} to {pk['red_off']*1000:.2f} ms.")
print('PASS. Calculations and idealized simulations only.')
