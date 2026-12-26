"""Small-signal design checks, independent of the KiCad drawing code."""
from pathlib import Path
import tempfile, subprocess, math, itertools

model='''Rastouille S5.1 DC checks
* One channel of each kind. The two divider loads are shared.
V3 d 0 3.3
Rpi d ref 201
Raux d ref 330
Vref ref 0 3
Iadc ref 0 170u
Rpots ref 0 {100k/12}
Rin1 ref bi 15.4k
Rin2 bi 0 10k
Rout1 ref bo 24.3k
Rout2 bo 0 10k
Vcv jack 0 0
Rinput jack sum 100k
Rf input sum 27k
Cf input sum 2.2n
Bfirst input 0 v=min(v(d),max(0,1e6*(v(bi)-v(sum))))
Riso input mux 100
Rmux mux 0 1G
* One DAC code per volt of control source.
Vcode count 0 0
Bdac dac 0 v=0.0005*v(count)
Rdac dac summing 10k
Rofb drive summing 60.4k
Cofb drive summing 470p
Boutput drive 0 v=min(11.5,max(-11.5,1e6*(v(bo)-v(summing))))
Rseries drive loaded 1000
Rload loaded 0 100k
* Generic small-signal transistor and reverse diode. No GPIO internal pull-up.
Vgate trig 0 0
Rgate trig base 100k
Roff base 0 100k
Dprotect 0 base Dgeneric
Qedge edge base 0 Ngeneric
Rpull d edge 10k
.model Dgeneric D(Is=3n N=1.8)
.model Ngeneric NPN(BF=100 IS=6f)
.control
set wr_singlescale
dc Vcv -5 5 5
wrdata cv.dat v(mux) v(bi) v(bo) i(Vref)
dc Vcode 0 4095 1
wrdata out.dat v(drive) v(loaded)
dc Vgate -12 12 0.05
wrdata edge.dat v(edge) v(base)
quit
.endc
.end
'''
def check():
    with tempfile.TemporaryDirectory() as work:
        f=Path(work)/'check.cir'
        f.write_text(model)
        subprocess.run(['ngspice','-b',str(f)],check=True,cwd=work,capture_output=True)
        def read(name):
            return [list(map(float,x.split())) for x in (Path(work)/name).read_text().splitlines()]
        cv,dac,gate=map(read,['cv.dat','out.dat','edge.dat'])
    assert len(cv)==3 and len(dac)==4096 and len(gate)==481
    print('Rastouille S5.1    /    ngspice DC + analytical bounds')
    print('Ideal reference, behavioural op-amps, typical ADC load and illustrative trigger transistor.')
    for jack,mux,bi,bo,ishunt in cv:
        assert abs(mux-(1.5-.27*jack))<.00001
        print(f'CV {jack:+.1f} V -> {mux:.5f} V')
    print(f'Input bias {bi:.6f} V, output bias {bo:.6f} V, nominal shunt {ishunt*1000:.3f} mA')
    assert .0015<ishunt<.0018
    for code,drive,load in dac:
        assert abs(drive-(7.04*3/3.43-.00302*code))<.00006
        assert abs(load-drive/1.01)<.00001
        if code in [383,2039,3695]:
            print(f'Code {int(code):4} -> {drive:+.5f} V high Z, {load:+.5f} V into 100k')
    assert all(hi[1]<lo[1] for lo,hi in zip(dac,dac[1:]))
    print('All 4096 ideal DAC codes monotone. One DAC step is 3.02 mV at the driver.')
    for v,edge,base in gate:
        if v<.5:assert edge>3.1 and base>-.9
        if v>2.5:assert edge<.2
        if int(round(v*100)) in [-1200,0,500,1200]:
            print(f'TRIG {v:+.1f} V -> collector {edge:.4f} V, base {base:.4f} V')
    # Stress assumptions, not guaranteed tolerances of the assembled product.
    shunt=[]
    for supply,ref,r,pots,adc in itertools.product((3.15,3.45),(2.997,3.003),(.99,1.01),(.8,1.2),(.00015,.00025)):
        shunt.append((supply-ref)*(1/201+1/(330*r))-ref*(12/(1e5*pots)+1/25400+1/34300)-adc)
    print(f'Shunt sensitivity {1000*min(shunt):.3f} to {1000*max(shunt):.3f} mA for stated corners')
    assert min(shunt)>.0001 and max(shunt)<.015
    print('Corners assume 3V3 3.15..3.45 V, REF3 ±0.1%, pots ±20%, R1 ±1%, Iadc 150..250 uA, other parts nominal.')
    print('Output fault bound to ground at 13.2 V and 990 ohm minimum:',round(13.2**2/990,3),'W per series resistor')
    print('Feedback poles %.1f Hz input, %.1f Hz output' % tuple(1/(2*math.pi*r*c) for r,c in [(27e3,2.2e-9),(60.4e3,470e-12)]))
    print('No models for switching ripple, mux transients, protection leakage, actual offsets, thermals or startup.')
if __name__=='__main__':check()
