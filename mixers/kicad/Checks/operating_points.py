#!/usr/bin/env python3
"""A2.3.1 calculation and SPICE regressions. Use Python 3 and ngspice. No device macro-models."""
from pathlib import Path
import math, itertools, re, subprocess, tempfile
assert __debug__
here=Path(__file__).resolve().parent
def run(stem):
    with tempfile.TemporaryDirectory() as td:
        s=subprocess.run(['ngspice','-b',str(here/(stem+'.cir'))],cwd=td,stderr=subprocess.STDOUT,stdout=subprocess.PIPE,text=True,check=True).stdout
    assert not re.search(r'failed|aborted|fatal|error:',s,re.I),s
    if stem=='phones':
        levels=[float(row[1]) for row in re.findall(r'(?m)^\d+\s+([-+.\deE]+)\s+([-+.\deE]+)',s)]
        assert len(levels)==101 and all(a<b for a,b in zip(levels,levels[1:]))
    return {k:float(v)for k,v in re.findall(r'(?m)^([a-z][a-z_0-9]*)\s+=\s+([-+.\deE]+)',s)}
def rng(x,t=.001):
    return [x*(1-t),x*(1+t)]
def bounds(a):
    x=list(a)
    return min(x),max(x)
def show(label,s):
    print(label+'  '+s)

# 1. Audio chain AC response (1 kHz, 20 Hz, 20 kHz, 32R and 250R phones with 5k6 I/V)
a=run('audio')
assert -0.40<a['unity_db']<-0.20 and a['bass_db']>a['unity_db']-0.05 and a['high_db']>a['unity_db']-0.20
assert -14.0<a['phones_db_32']<-12.5 and -13.0<a['phones_db_250']<-11.5
# Check OPA1688 peak current into 32R at 10 Vpk main bus stays under 75 mA limit
ipk_32_hot=(10.0*5600/22000)/(32+4.75)
assert ipk_32_hot<0.075,ipk_32_hot
show('Audio',f"1 kHz main {a['unity_db']:.3f} dB (20 Hz {a['bass_db']:.3f}, 20 kHz {a['high_db']:.3f}) into 100k. Phones {a['phones_db_32']:.3f} dB (32R, {ipk_32_hot*1e3:.1f} mA pk @ 10 Vpk) / {a['phones_db_250']:.3f} dB (250R) at CW.")

# 2. Headphone two-slope taper (RV7)
p=run('phones')
assert -20<p['gain_50']<-17 and p['gain_0']<-95 and abs(p['gain_100'])<0.01
show('Phones',', '.join(f"{n}% {p['gain_'+str(n)]:.2f} dB" for n in (0,25,50,75,90,100))+' / 101 monotonic electrical positions')

# 3. Channel single-gang B10k + 1k shunt CV taper (RV1..RV6)
vspan=5*19600/(10000+19600)
ch_gains=[]
for pct in range(101):
    rot=pct/100
    if pct==0: v=vspan
    elif pct==100: v=0.0
    else:
        rccw=10000*rot; rcw=10000*(1-rot)
        rbot=rcw*1000/(rcw+1000)
        v=vspan*rbot/(rccw+rbot)
    ch_gains.append(-v/0.033)
assert all(a<b for a,b in zip(ch_gains,ch_gains[1:]))
assert ch_gains[0]<-99 and -16<ch_gains[50]<-13 and -6<ch_gains[90]<-4.5 and abs(ch_gains[100])<0.001
show('Channel pot',', '.join(f"{n}% {ch_gains[n]:.2f} dB" for n in (0,25,50,75,90,100))+' / 101 monotonic electrical positions (single-gang B10k + 1k)')

# 4. Asymmetric clickless mute slew + 220k fast power-up mute + decoupled fast B:CV path
m=run('mute')
for key,start,lo_ms,hi_ms in [('to_20',1,0.8,2.5),('to_3',1,2.5,6.0),('to_1',1,5.0,12.0),('close_20',51,2.5,5.0),('close_60',51,10.0,18.0)]:
    solo,linked=[1000*m[x+'_'+key]-start for x in ('bare','fit')]
    assert lo_ms<solo<hi_ms and lo_ms<linked<hi_ms and abs(solo-linked)<0.25,(key,solo,linked)
    show('TEMP '+key,f"solo {solo:.3f}, linked {linked:.3f}, difference {abs(solo-linked):.3f} ms")
for x in ('bare','fit'):
    assert m[x+'_idle']/.033<0.02
show('Nominal live CV bias',f"solo {m['bare_idle']/.033:.4f}, linked {m['fit_idle']/.033:.4f} dB attenuation, ideal amplifiers")
tau_pu=(220e3+150e3)*100e-9
pu_10=-vspan*(1-math.exp(-0.010/tau_pu))/0.033
pu_50=-vspan*(1-math.exp(-0.050/tau_pu))/0.033
assert pu_10<-20 and pu_50<-70
show('Power-up mute',f"220k pull-up + 150k/100n (tau={tau_pu*1e3:.1f} ms): {pu_10:.1f} dB at 10 ms, {pu_50:.1f} dB at 50 ms")
fast_rise_us=(m['fast_rise']-0.020)*1e6
fast_fall_us=(m['fast_fall']-0.025)*1e6
assert 5<fast_rise_us<100 and 5<fast_fall_us<100,(fast_rise_us,fast_fall_us)
show('Fast B:CV path',f"0->90% rise {fast_rise_us:.1f} us, 100->10% fall {fast_fall_us:.1f} us (decoupled from clickless mute)")

# 5. TLV9064 + SSI2164 stereo VCA tracking estimate (SSI2164 ~0.07 dB typ + TLV9064 ~0.043 dB typ)
max_ch_err=3.32*0.0016/0.033
typ_opamp_err=math.sqrt(2)*3.32*0.0003/0.033
typ_total_err=math.hypot(typ_opamp_err,0.07)
assert max_ch_err<0.17
show('TLV9064+SSI tracking',f"typical L/R mismatch ~{typ_total_err:.2f} dB (op-amp {typ_opamp_err:.3f} dB + SSI2164 ~0.07 dB); op-amp worst-case per-side {max_ch_err:.3f} dB")

# 5b. Two-pole op-amp phase margin & bandwidth check across all compensated stages (10 pF stray Cin, 75 deg intrinsic PM)
def stage_pm(gbw,rf,rg,cin_pf,cf_pf,pm_int=75.0):
    # Second pole placed to yield pm_int at unity-gain crossover f=gbw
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
    ('B-CV cmd 100k',10e6,100e3,100e3,10,10),
    ('B-MIX meter inv 100k',16e6,100e3,100e3,10,10),
    ('B-SEND UP diff 47k',16e6,47e3,47e3,10,10),
    ('B-MIX MAIN diff 22k',16e6,22e3,22e3,10,10),
    ('Out inv 10k',16e6,10e3,10e3,10,22),
    ('B-CV 300k stages',10e6,300e3,50e3,10,10),
    ('B-MIX VC summer 23k2',10e6,23.2e3,10e3,10,10),
    ('B-MIX HP knee 30k',10e6,30e3,10e3,10,10),
    ('B-CV knee 40k',10e6,40e3,10e3,10,10),
    ('B-MIX in inv 68k',16e6,68e3,68e3,10,10),
]
pms=[stage_pm(*c[1:]) for c in pm_cases]
min_pm=min(x[0] for x in pms); min_bw=min(x[1] for x in pms)
assert min_pm>=65.0 and min_bw>=50e3,(pms)
show('Phase margin',f"all {len(pm_cases)} compensated gain stages pass (10 pF stray Cin, 75 deg intrinsic): min PM {min_pm:.1f} deg, min corner {min_bw/1e3:.1f} kHz")

# 6. Send pot midpoint loading (A10k into 47k)
def drop(f,pot,rs):
    return -20*math.log10(1+pot*f*(1-f)/rs)
assert all(drop(v,1e4,47000)==0 for v in (0,1))
show('Send taper',f"midpoint {drop(.5,10000,47000):.3f} dB nominal, {drop(.5,12000,46953):.3f} dB with +20% pot and -0.1% resistor")

# 7. TMUX1574 powered-off safety
corner=max((5.25+0.05)*bot/(top+series+bot) for top,bot,series in itertools.product(rng(1900),rng(2000),rng(100,.01)))
assert corner<3.0
show('TMUX1574',f"maximum {corner:.3f} V on CV input with +50 mV ground error and 5.25 V source. Min positive range limit during ramp 3.0 V, off 3.6 V.")

# 8. LTC2909 rail thresholds & Omron G6K-2F-Y 5V relay coil current
lo,hi=bounds(t*(1+u/b) for t,u,b in itertools.product(rng(.5,.015),rng(191000),rng(10000)))
nl,nh=bounds(t+(t-r)*u/b for t,r,u,b in itertools.product(rng(.5,.015),rng(1,.015),rng(210000),rng(10000)))
assert 9<lo<=hi<11 and -11<nl<=nh<-9
show('Rail thresholds',f"positive {lo:.3f} .. {hi:.3f} V, negative {nl:.3f} .. {nh:.3f} V, control 4.35 .. 4.50 V")
ic_lo,ic_hi=(4.75-0.10)/(237*1.10),5.25/(237*0.90)
assert 0.015<ic_lo<ic_hi<0.030
show('G6K-2F-Y relay',f"5 V coil current {ic_lo*1e3:.2f} .. {ic_hi*1e3:.2f} mA (pin 1 K+ to +5C, pin 8 K- to 2N7002, BAT54WS flyback)")

# 9. Output short-circuit dissipation (470R 0.5W 1206 at +/-12.5V worst rail)
p_out_short=12.5**2/(470*0.99)
assert p_out_short<0.40
show('Output 470R short',f"worst sustained short at 12.5 V: {p_out_short*1e3:.1f} mW (< 500 mW 1206 rating, {12.5/465*1e3:.1f} mA)")

# 10. L78M05 preload & regulator
assert 4.75/(910*1.01)>.005 and 5.25**2/(910*.99)<.04
show('Regulator',f"minimum preload {4750/(910*1.01):.2f} mA. Worst resistor dissipation {5250*5.25/(910*.99):.1f} mW")

# 11. Supervisor sequencing
total=0
for sequence,bad,delay in itertools.product(itertools.permutations(range(3)),range(3),(150,200,260)):
    elapsed=0
    for tick in range(600):
        rails=[12.0,-12.0,5.0]
        for j,r in enumerate(sequence):
            if tick<(j+1)*25:rails[r]=0
        if 365<=tick<412:rails[bad]=0
        good=rails[0]>10.05 and rails[1]<-10.0 and rails[2]>4.425
        elapsed=elapsed+1 if good else 0
        enable=elapsed>delay
        assert enable==((75+delay<=tick<365) or tick>=412+delay)
    total+=1
show('Supervisor',f"{total} ideal logic timing cases. No transition or transient suppression guarantee.")

# 12. Idle LED offset corners (470k / 100k divider, TLV9064 +/-1.6 mV max Vos)
corners=list(itertools.product([4.75,5.25],rng(470e3,.01),rng(1e3,.01),rng(470e3,.01),rng(100e3,.01),[-.0016,.0016]))
thresholds=[]
for supply,pull,emitter,top,bot,offset in corners:
    margin=supply*emitter/(pull+emitter)-offset
    assert margin>.008
    thresholds.append(margin*(top+bot)/bot)
typ=5/471*(470+100)/100
assert .040<min(thresholds)<typ<max(thresholds)<.085
show('Level LED',f"{len(corners)} ideal idle corners pass (TLV9064 +/-1.6 mV Vos). Detector turn-on {typ*1e3:.1f} mV nominal, {min(thresholds)*1e3:.1f} to {max(thresholds)*1e3:.1f} mV across corners after diodes.")

# 13. Isolated peak warning
trip=5*10000/(26100+10000)*(470000+100000)/100000
release=math.log(2)*470000*47e-9
assert 7.8<trip<8.0 and .014<release<.017
show('Peak warning',f"{trip:.3f} V at PK (~8.3 V on bus with 4k7 isolation). Hold node reaches 50% in {1000*release:.2f} ms.")
pk=run('peak')
assert pk['low_level']>4.9 and max(pk['warning'],pk['positive'])<.1
assert min(pk['clear'],pk['final_clear'])>4.5
assert .010<pk['red_on']<.0115 and .030<pk['red_off']<.045
show('Peak pulses',f"5 V stays green. Both signs of 9 V assert red and recover. First red interval {pk['red_on']*1000:.2f} to {pk['red_off']*1000:.2f} ms.")
print('PASS. Calculations and idealized simulations only.')
