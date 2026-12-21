#!/usr/bin/env python3
"""A2.2 calculation and SPICE regressions. Use Python 3 and ngspice. No device macro-models."""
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
a=run('audio')
assert abs(a['unity_db']+0.276)<0.002 and abs(a['phones_db_32']+19.86)<0.02
show('Audio',f"1 kHz main {a['unity_db']:.3f} dB into 100k. Phones {a['phones_db_32']:.3f} dB into 32 ohms at CW.")
p=run('phones')
assert -20<p['gain_50']<-17 and p['gain_0']<-95 and abs(p['gain_100'])<0.01
show('Phones',', '.join(f"{n}% {p['gain_'+str(n)]:.2f} dB" for n in (0,25,50,75,90,100))+' / 101 monotonic electrical positions')
m=run('mute')
for key,start in [('to_20',1),('to_3',1),('to_1',1),('close_20',36),('close_60',36)]:
    solo,linked=[1000*m[x+'_'+key]-start for x in ('bare','fit')]
    assert 0<solo<7.2 and 0<linked<7.2 and abs(solo-linked)<.25
    show('TEMP '+key,f"solo {solo:.3f}, linked {linked:.3f}, difference {abs(solo-linked):.3f} ms")
for x in ('bare','fit'):
    assert m[x+'_idle']/.033<.1
show('Nominal live CV bias',f"solo {m['bare_idle']/.033:.3f}, linked {m['fit_idle']/.033:.3f} dB attenuation, ideal amplifiers")
# Loaded track relative to open circuit. The tap fraction is electrical.
def drop(f,pot,rs):
    return -20*math.log10(1+pot*f*(1-f)/rs)
assert all(drop(v,1e4,47000)==0 for v in (0,1))
show('Send taper',f"midpoint {drop(.5,10000,47000):.3f} dB nominal, {drop(.5,12000,46953):.3f} dB with +20% pot and -0.1% resistor")
# B-CV and B-MIX copper share ground. 100R source at 1%, receiver pair at 0.1%.
corner=max((5.25+0.05)*bot/(top+series+bot) for top,bot,series in itertools.product(rng(1900),rng(2000),rng(100,.01)))
assert corner<3.0
show('TMUX1574',f"maximum {corner:.3f} V on CV input with +50 mV ground error and 5.25 V source. Min positive range limit during ramp 3.0 V, off 3.6 V.")
# Thresholds include ADJ and REF accuracy, 0.1 percent divider error. Not diode or input leakage.
lo,hi=bounds(t*(1+u/b) for t,u,b in itertools.product(rng(.5,.015),rng(191000),rng(10000)))
nl,nh=bounds(t+(t-r)*u/b for t,r,u,b in itertools.product(rng(.5,.015),rng(1,.015),rng(210000),rng(10000)))
assert 9<lo<=hi<11 and -11<nl<=nh<-9
show('Rail thresholds',f"positive {lo:.3f} .. {hi:.3f} V, negative {nl:.3f} .. {nh:.3f} V, control 4.35 .. 4.50 V")
# Conservative LED envelope for Q9 sinking. 0.20 V assumed upper drop, 1.0..1.50 V per series LED.
low=(4.35-2*1.50-.20)/202
high=(5.25-2*1.00)/198
assert .005<=low and high<.030
show('PhotoMOS',f"enabled LED current {1000*low:.2f} .. {1000*high:.2f} mA under the stated assumptions")
assert 4.75/(910*1.01)>.005 and 5.25**2/(910*.99)<.04
show('Regulator',f"minimum preload {4750/(910*1.01):.2f} mA. Worst resistor dissipation {5250*5.25/(910*.99):.1f} mW")
# Logical delay model, 1 ms ticks. Three start orders times two and three first-failing rails.
# Test all orderings at min/typ/max timer settings. Comparator and contact lags are separate.
total=0
for sequence,bad,delay in itertools.product(itertools.permutations(range(3)),range(3),(150,200,260)):
    elapsed=0
    for tick in range(600):
        rails=[11.6,-11.6,5.0]
        for j,r in enumerate(sequence):
            if tick<(j+1)*25:rails[r]=0
        if 365<=tick<412:rails[bad]=0
        good=rails[0]>10.05 and rails[1]<-10.0 and rails[2]>4.425
        elapsed=elapsed+1 if good else 0
        enable=elapsed>delay
        assert enable==((75+delay<=tick<365) or tick>=412+delay)
    total+=1
show('Supervisor',f"{total} ideal logic timing cases. No transition or transient suppression guarantee.")
# Off-state emitter bias at the meter. Include +/- 4.5 mV DC offset at the input.
# The divider at the detector is 180k/39k. This calculation starts after the diodes.
corners=list(itertools.product([4.75,5.25],rng(470e3,.01),rng(1e3,.01),rng(180e3,.01),rng(39e3,.01),[-.0045,.0045]))
thresholds=[]
for supply,pull,emitter,top,bot,offset in corners:
    margin=supply*emitter/(pull+emitter)-offset
    assert margin>.005
    thresholds.append(margin*(top+bot)/bot)
typ=5/471*(180+39)/39
assert .025<min(thresholds)<typ<max(thresholds)<.1
show('Level LED',f"{len(corners)} ideal idle corners pass. Detector turn-on {typ*1e3:.1f} mV nominal, {min(thresholds)*1e3:.1f} to {max(thresholds)*1e3:.1f} mV across corners after the diodes.")
# Detector reference, diode drop not included. Release at 50 percent VCC is illustrative.
trip=5*10000/(26100+10000)*(470000+100000)/100000
release=math.log(2)*470000*47e-9
assert 7.8<trip<8.0 and .014<release<.017
show('Peak warning',f"{trip:.3f} V after diodes. Hold node reaches 50% in {1000*release:.2f} ms.")
pk=run('peak')
assert pk['low_level']>4.9 and max(pk['warning'],pk['positive'])<.1
assert min(pk['clear'],pk['final_clear'])>4.5
assert .010<pk['red_on']<.011 and .030<pk['red_off']<.045
show('Peak pulses',f"5 V stays green. Both signs of 9 V assert red and recover. First red interval {pk['red_on']*1000:.2f} to {pk['red_off']*1000:.2f} ms at illustrative logic thresholds.")
print('PASS. Calculations and idealized simulations only.')
