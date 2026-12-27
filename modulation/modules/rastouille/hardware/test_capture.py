"""Model S7.5 Schmitt dividers, then pass ngspice edge times to the firmware."""
import itertools, os, subprocess, tempfile
from pathlib import Path

here=Path(__file__).resolve().parent
assert __debug__

def trip(v,off,low,high,r,up,down,fb,rt,rb):
    ref=v*rb/(rt+rb)+off
    def threshold(out):
        return ref + r*((ref-v)/up+ref/down+(ref-out)/fb)
    return threshold(low),threshold(high)

def corners():
    nominal=[100e3,20e3,20e3,274e3,10e3,9760]
    print('Nominal trip %.3f V up, %.3f V down'%trip(3.3,0,0,3.3,*nominal))
    points=[]
    for resistors in itertools.product((.999,1.001),repeat=6):
        rs=[x*y for x,y in zip(resistors,nominal)]
        for v,off,lo,drop in itertools.product((3.15,3.45),(-.003,.003),(0,.1),(0,.1)):
            points.append(trip(v,off,lo,v-drop,*rs))
    up,down=zip(*points)
    print('%d DC corners, rise %.3f to %.3f V, release %.3f to %.3f V at buffer'%(
          len(points),min(up),max(up),min(down),max(down)))
    assert min(up)>1.7 and max(up)<2.4 and min(down)>.5 and max(down)<1.1

def spice(folder,mask,low,high,ohms,corner,adc=None):
    # Behavioural followers, Schmitt stage and ADC load, no vendor macromodels.
    # Source, return and input C locations match Panel, Core and passive X.
    location='cv' if mask==192 else 'tip'
    pull='220k' if mask==48 else '2.2meg'
    supply=3.30+.15*corner
    slew=.0004 if not corner else .0002
    deck=f"""S7.5 three pulses, 100 us high and low
Vsrc src 0 pulse({low} {high} 100u 10n 10n 99.99u 200u)
Rsrc src tip {max(.001,ohms)}
Rtip {location} 0 {pull}
R1 tip cv 2210
C1 cv 0 {2.2*(1+.05*abs(corner))+.1}n
* Unity servo with 800 kHz pole, slew limit and isolated output
Cdrv drv 0 1n
Bservo 0 drv I=min({slew},max(-{slew},.005*(v(cv)-v(drv))))
Ebuf buf 0 drv 0 1
R2 buf adc 2210
C2 adc 0 22n
Radc adc bias 1meg
Vbias bias 0 2.25
Vcc rail 0 {supply}
Rtop rail ref 10k
Rbottom ref 0 9760
Cref ref 0 100n
Rseries buf cmp 100k
Rup rail cmp 20k
Rdown cmp 0 20k
Rfb cmp gate 274k
Cpin cmp 0 15p
Bcomp out 0 V={supply/2}*(1+tanh((v(cmp)-v(ref)-{.003*corner})*2000))
Rdelay out gate 100
Cdelay gate 0 1n
.tran 100n 699u
.control
set wr_singlescale
run
wrdata results v(gate) v(adc)
quit
.endc
.end
"""
    (folder/'input.cir').write_text(deck)
    out=subprocess.run(['ngspice','-b','input.cir'],cwd=folder,
                       capture_output=True,text=True,check=True)
    assert 'aborted' not in out.stderr.lower(),out.stderr
    state=False
    times=[]
    for line in (folder/'results').read_text().splitlines():
        t,y,voltage=map(float,line.split())
        if adc is not None and t*1e6>=len(adc):
            adc.append(round(32768+3200*voltage))
        if state!=(y>supply/2):
            state=not state
            times.append(t*1e6)
    assert t>=.000698 and len(times)==6,(mask,low,high,ohms,corner,times)
    return times

def sweep(folder):
    delays=[]
    rows=[]
    for mask in [15,48,192]:
        for low,high in [(0,3.3),(0,5),(0,9),(0,10),(-5,5)]:
            for src,c in itertools.product((0,1000,2000),(-1,0,1)):
                ts=spice(folder,mask,low,high,src,c)
                rows.append(' '.join(map(str,[mask,*ts])))
                delays.append([t-100*(i+1) for i,t in enumerate(ts)])
    print('%d ngspice transients, three 100 us pulses with 100 us gaps each'%len(rows))
    rise=[t for row in delays for t in row[::2]]
    fall=[t for row in delays for t in row[1::2]]
    print('Gate rise delay %.2f..%.2f us, fall delay %.2f..%.2f us'%(
           min(rise),max(rise),min(fall),max(fall)),flush=True)
    binary=folder/'phase'
    subprocess.run([os.environ.get('CXX','c++'),'-O2','-Wall','-Wextra','-std=c++17',
                    str(here/'bench/phase.cpp'),'-o',str(binary)],check=True)
    subprocess.run([str(binary)],input='\n'.join(rows)+'\n',text=True,check=True)

if __name__=='__main__':
    corners()
    with tempfile.TemporaryDirectory() as td:sweep(Path(td))
