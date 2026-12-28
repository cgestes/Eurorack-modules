"""Reproduce the X divider checks and run a transient detector model using ngspice."""
import itertools, subprocess, sys, tempfile
from pathlib import Path
from math import inf

def corners():
    # Assume ±100 nA total leakage into a detector including the clamp and cable.
    # Bound shared 1k feed drop at 10 mV over both loads in static operation.
    for load in ('absent','empty','patched'):
        margins=[]
        for a,b,c,d,e,f,g,h,i,j,k,l in itertools.product((-1,1), repeat=12):
            supply=3.30+.15*a
            top=150e3*(1+.01*b)
            bot=270e3*(1+.01*c)
            trip=supply*bot/(bot+top)+.010*d
            up=1.2e6*(1+.01*e) if load!='absent' else inf
            down=3.3e6*(1+.01*f)
            rt=2.2e6*(1+.01*g)
            back=rt+2210*(1+.001*h)+390e3*(1+.01*i) if load=='empty' else inf
            sense=((supply-(.010 if j==1 else 0))/up+100e-9*k+30e-9*l*rt/back)/(1/up+1/down+1/back)
            margin=sense-trip if load=='patched' else trip-sense
            margins.append(margin)
        print(f'{load:8} {len(margins)} DC corners, min margin {min(margins)*1000:.1f} mV')
        assert min(margins)>.1
    # Compare against the nominal divider at a fixed source impedance.
    # This is the tolerance contribution only, before per-unit calibration.
    for source in (0,1000):
        nominal=2.2e6/(2.2e6+2210+source)
        errors=[]
        for a,b in itertools.product((-1,1),repeat=2):
            r=2.2e6*(1+.01*a)
            ratio=r/(r+2210*(1+.001*b)+source)
            errors.append(abs(ratio/nominal-1))
        assert max(errors)<16e-6
        print(f'R77/78 1%, 2k21 0.1%, {source} ohm source. Max divider error {max(errors)*1e6:.2f} ppm at fixed source')
    current=[]
    for a,b,c,d,e in itertools.product((-1,1), repeat=5):
        rail=3.30+a*.15
        ref=3+b*.003
        load=16*ref/(100e3*(1+.20*c))+4*ref/(4.7e6*.99)+(200+50*d)*1e-6
        current.append((rail-ref)*(1/201+1/(330*(1+.01*e)))-load)
    assert min(current)>100e-6 and max(current)<15e-3
    print('16-pot REF3 model, shunt current %.3f to %.3f mA'%(min(current)*1e3,max(current)*1e3))
    # The 4M7 returns introduce modest, predictable loading of the pot wipers.
    droop=max(x-x/(1+x*(1-x)*100e3/4.7e6) for x in [n/1000 for n in range(1001)])
    print('B100k + 4M7 nominal max wiper deviation %.3f%% of span'%(100*droop))
    assert droop<.004

# Limitations: ideal contact, 100 pF lumped sense cable, first CV filter,
# no contact overlap, offset, leakage, noise or op-amp dynamics in this model.
# Start empty, insert at 50 ms, remove at 250 ms. Include a grounded patch.
def transient(folder,v,nf, *, eco=False, sense_nf=1.1):
    circuit=f"""X presence at {v} V
VCC rail 0 3.3
Rbias rail ref 1000
Rup ref xd {2 if eco else 1.2}meg
Rdown xd 0 {4.7 if eco else 3.3}meg
Csense xd 0 {sense_nf}n
Rtn xd normal 390k
Snormal normal tip 0 inserted contact
Scable source tip inserted 0 contact
.model contact sw(ron=0.1 roff=1e13 vt=0 vh=0)
Vinsert inserted 0 pulse(-1 1 50m 1u 1u 200m 1)
Vpatch source 0 {v}
Rin tip cv 2210
Rret cv 0 2.2meg
Ccv cv 0 {nf}n
* Approximate clamp envelope. Referencing to ideal rails ignores backfeed.
Blow 0 xd I=max(0,(-0.3-v(xd))/20)
Bhigh xd 0 I=max(0,(v(xd)-3.6)/20)
.control
set wr_singlescale
tran 20u 500m
wrdata results v(xd) v(cv)
quit
.endc
.end
"""
    (folder/'x.cir').write_text(circuit)
    subprocess.run(['ngspice','-b','x.cir'],cwd=folder,check=True,capture_output=True)
    data=[list(map(float,row.split())) for row in (folder/'results').read_text().splitlines()]
    assert data[-1][0]>=.49999
    threshold=3.3*150/260 if eco else 3.3*270/420
    assert data[0][1]<threshold and data[-1][1]<threshold
    assert all(x>threshold and abs(tip-v*2.2e6/(2.2e6+2210))<.001 for t,x,tip in data if .060<t<.249)
    rise=min(t for t,x,_ in data if .050<t<.25 and x>threshold)
    fall=min(t for t,x,_ in data if .250002<t and x<threshold)
    if not eco: print(f'Patch {v:+3} V, nominal insert {(rise-.050)*1000:.2f} ms, removal {(fall-.250002)*1000:.2f} ms before debounce')
    assert rise<.060 and fall<.4
    return (fall-.250002)*1000

if __name__=='__main__':
    if '--eco' in sys.argv:
        with tempfile.TemporaryDirectory() as work:
            for sense in (0.6,1.1,1.5):
                delays=[transient(Path(work),v,nf,eco=True,sense_nf=sense)
                        for v,nf in itertools.product((-10,0,5,10),(2.09,2.31))]
                print(f'J1.2 {sense} nF total, max removal {max(delays):.2f} ms before debounce')
                assert max(delays)<8
        sys.exit(0)
    corners()
    with tempfile.TemporaryDirectory() as work:
        for nf in (15,2.2):
            print(f'First capacitor {nf} nF')
            delays=[transient(Path(work),v,nf) for v in [-10,0,5,10]]
            if nf==2.2:
                assert max(delays)<8
