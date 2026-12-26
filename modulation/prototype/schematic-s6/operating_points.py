"""Reproducible Rastouille S6 nominal checks. Supply an optional TI SBOMA34D archive."""
import argparse
import hashlib
import itertools
import math
import subprocess
import tempfile
import zipfile
from pathlib import Path


def simulate(directory, deck):
    circuit = directory/'test.cir'
    circuit.write_text(deck + '\n.end\n')
    result = subprocess.run(['ngspice','-b',circuit.name], cwd=directory,
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    if result.returncode or 'Error' in result.stdout or 'aborted' in result.stdout:
        raise RuntimeError(result.stdout)


def read(path):
    for line in path.read_text().splitlines():
        yield tuple(map(float,line.split()))


def front_end():
    print('CV input / ideal source, two 2.21k + 15n sections and nominal 1M ADC')
    r,c,adc=2210,15e-9,1e6
    dc=adc/(adc+2*r)
    for jack in [-5,0,5,10]:
        print(f'{jack:3} V -> panel {jack*(adc+r)/(adc+2*r):+.6f} V, at U9 {jack*dc:+.6f} V')
    for source in (0,1000):
        for hz in (0,1024,4000,8000,16000):
            y=2j*math.pi*hz*c
            # Shunt at the tip before the two RC sections.
            rs=source/(1+source/120000)
            transfer=1/(1+source/120000)/((1+(r+rs)*y)*(1+r*(y+1/adc))+(r+rs)*(y+1/adc))
            print(f'Zsource {source:4} ohm / {hz:5} Hz -> {20*math.log10(abs(transfer)):7.3f} dB')
            if not (source or hz): assert abs(dc-transfer)<1e-10
    print('CV samples are staggered by 31.25 us. Strong above-band signals can alias.')
    for span in (10.24,20.48):
        print(f'ADC span {span:g} V -> {span*1e6/(65536*dc):.3f} uV/count at jack for ideal source')
    corners=[]
    for supply,vref,feed,pot,load in itertools.product((3.15,3.45),(2.997,3.003),(.99,1.01),(.8,1.2),(150e-6,250e-6)):
        corners.append((supply-vref)*(1/201+1/(330*feed))-12*vref/(100e3*pot)-load)
    assert min(corners)>.0001 and max(corners)<.015
    print('LM4040 shunt current %.3f to %.3f mA for stated corners'% (min(corners)*1e3,max(corners)*1e3))
    print('3V3 3.15..3.45 V, reference +/-0.1%, feed +/-1%, pots +/-20%, ADC 150..250 uA, onboard feed 201 ohm.')


def detection():
    from itertools import product
    import re
    print('S6.1 normal-contact detectors / no test waveform, DC model')
    print('120k tip return parallel with nominal 1M + 4.42k -> %.1f ohm CV load.'%(1/(1/120000+1/1004420)))
    # The sense node has a 100k pull-up, 150k pull-down and 560k series leg.
    # Include wide effective ADC bias/impedance assumptions, not a measured equivalent.
    print('0.1% divider parts, 1% CV and TRIG returns, SCAN3 2.989..3.011 V, +/-10 nA sense leakage.')
    print('ADC loading stress case 0.9..1.1 M to 0..5.25 V behind both input resistors.')
    for kind in ['plug','empty CV','empty TRIG','contact overlaps +/-13.2 V']:
        volts=[];delta=[];tips=[]
        for a,b,r,d,e in product([.999,1.001],repeat=5):
            for supply,u,z,v,leak in product([2.989,3.011],[.99,1.01],[904420,1104420],[0,5.25],[-1e-8,1e-8]):
                A,B,R=100e3*a,150e3*b,560e3*r
                trip=supply*(140*e)/(100*d+140*e)
                if kind=='plug': tip,load=0,math.inf
                elif kind=='empty CV':
                    load=1/(1/(120000*u)+1/z)
                    tip=v*load/z
                elif kind=='empty TRIG': tip,load=0,200000*u
                else: tip,load=(-13.2 if v==0 else 13.2),0
                sense=(supply/A+tip/(R+load)+leak)/(1/A+1/B+1/(R+load))
                volts.append(sense)
                delta.append(sense-trip)
                if math.isfinite(load):tips.append(tip+(sense-tip)*load/(R+load))
        print(f'{kind}: sense {min(volts):.4f}..{max(volts):.4f} V, relative to TRIP {min(delta)*1000:+.1f}..{max(delta)*1000:+.1f} mV')
        if kind=='plug': assert min(delta)>.033
        elif kind.startswith('empty'):
            assert max(delta)<-.033
            print(f'  tip {min(tips):.3f}..{max(tips):.3f} V')
            if kind=='empty TRIG':assert max(tips)*.505<.3
        else: assert min(volts)>0 and max(volts)<3.15
    print('Allow 8 mV offset plus 25 mV full hysteresis. Max overlap current bound with power off %.1f uA per TN.'%(13.2e6/(560000*.999)))
    print('Key ladder / modeled counts, not measured error limits')
    print('0.1% resistors, +/-2 uA net leakage, VOL 0..40 mV, REF3 +/-0.1%, buffer error +/-8 mV, ADC +/-10 counts.')
    source=(Path(__file__).parent/'bench/patch.h').read_text()
    centers=[int(x) for x in re.search(r'centers\[8\]=\{(.*?)\}',source)[1].split(',')]
    previous=4096
    for code,center in enumerate(centers):
        readings=[]
        for a,b,c,g,k in product([.999,1.001],repeat=5):
            top=1/(4990*a)
            cv=(code&1)/(33200*c)
            tr=((code>>1)&1)/(16500*g)
            total=top+1/(49900*b)+cv+tr+(code>>2)/(8250*k)
            for ref,offset,leak,vc,vt in product([2.997,3.003],[-.008,.008],[-2e-6,2e-6],[0,.04],[0,.04]):
                voltage=((ref+offset)*top+leak+cv*vc+tr*vt)/total
                readings.append(4095*voltage/ref)
        lo=math.floor(min(readings)-10)
        hi=math.ceil(max(readings)+10)
        print(f'CV {code&1}, TRIG {(code>>1)&1}, key {code>>2}  {lo}..{hi}  accepted {center-55}..{center+55}')
        assert center-55<=lo<hi<=center+55<previous
        previous=center-55
    print('Verify contact wetting, ADC settling, inactive-channel leakage, VO low, buffer stability, unplug decay and actual jacks at temperature.')


def power():
    # Design allowances, not measurements or guaranteed bounds on unknown loads.
    print('Supply sizing / explicit normal-load assumptions')
    ctl,logic=0.25,0.010   # 5V converter output and converter-side VIO3
    va=0.0115+0.008+0.0005+logic+0.001
    v15=0.008+4*0.0013+4*10/50000
    neg=0.008+4*0.0013+4*5/50000
    print(f'Allow {ctl*1e3:g} mA at REG5 for Pico + panel, {logic*1e3:g} mA VIO3, {va*1e3:.1f} mA VA5 including U5.')
    print(f'U4 pass loss at 13.2 V in and 4.85 V out {(13.2-4.85)*va:.3f} W')
    print(f'V15 allocation {v15*1000:.1f} mA / 134 mA. Negative rail {1000*neg:.1f} mA. Each OUT into 50k.')
    incoming=(5*ctl/.8+15*v15/.7)/(10.8-.6)+va
    print(f'At +10.8 V, D1 drop 0.6 V, assumed efficiencies U1 80% and U3 70%, estimated +rail {incoming*1000:.0f} mA.')
    worst=14.25-.134*4.7*1.01
    print(f'V15 at a hypothetical 14.25 V and full 134 mA through R2 +1% = {worst:.3f} V.')
    print(f'Headroom at +10 V / 50k and 1010 ohm = {worst-10*1.0202:.3f} V at U11. U10 sees a local RC load.')
    assert worst>11.5 and v15<.134 and va<.15 and ctl<.5
    p=(15.75+13.2)**2/990
    print(f'At +15.75 V driver vs -13.2 V external, 990 ohm sees {p:.3f} W. Does not establish fault survival.')
    assert p<2
    print('SPI0 clock time (32 + 5 x 24) / 12.5 MHz = 12.16 us of 31.25 us. Gaps and computation excluded.')


def outputs():
    lsb=10/65536
    print(f'DAC81404 ideal step {lsb*1e6:.3f} uV. Endpoint is one count short of the positive limit.')
    for offset in (-5,0):
        last=-math.inf
        for n in range(65536):
            v=offset+n*lsb
            assert v>last and round((v-offset)/lsb)==n
            last=v
        print(f'65536 codes monotone {offset:+d} V to {last:+.7f} V. Zero at code {int(-offset/lsb)}.')
    print('Unity-gain DC sense after 1k. Verifying each channel range requires individual calibration.')


def opamp(archive):
    print('ngspice / TI OPAx197 model / 14.8 V, -11.65 V, ideal voltage DAC, nominal passives')
    with zipfile.ZipFile(archive) as model:
        lib=model.read('OPAx197.LIB')
    print('OPAx197.LIB SHA256',hashlib.sha256(lib).hexdigest())
    for load,cap in [(1e9,100e-12),(1e5,1e-9),(5e4,2e-9),(5e4,5e-9),(5e4,10e-9)]:
        with tempfile.TemporaryDirectory() as work:
            folder=Path(work)
            (folder/'OPAx197.LIB').write_bytes(lib)
            (folder/'.spiceinit').write_text('set ngbehavior=ps\n')
            simulate(folder,f'''Rastouille S6 channel A at 27 C
.include OPAx197.LIB
Vcc vcc 0 14.8
Vee vee 0 -11.65
Vdac dac 0 dc 0 ac 1 pwl(0 0 5u 0 5.1u 10 325u 10 325.1u 0 650u 0 650.1u -5 975u -5 975.1u 5 1300u 5)
R30 dac pos 2210
C41 pos 0 10n
Xamp pos neg vcc vee drive OPAx197
R31 jack neg 10k
C42 drive neg 220p
R32 drive jack 1k
Rload jack 0 {load}
Cload jack 0 {cap}
.control
set wr_singlescale
ac lin 3 1024 32000
wrdata curve.dat vdb(jack)
tran 0.1u 1300u
wrdata step.dat v(jack) v(drive)
quit
.endc''')
            curve=list(read(folder/'curve.dat'))
            step=list(read(folder/'step.dat'))
        assert len(curve)==3 and step[-1][0]>=1299e-6
        # Sample plateaus after >14 RC time constants, avoiding PSpice .dc convergence artefacts.
        dc=[(target, *min(step,key=lambda s:abs(s[0]-us*1e-6))[1:])
            for target,us in [(10,324),(0,649),(-5,974),(5,1299)]]
        err=max(abs(v-u) for u,v,_ in dc)
        assert err<.001 and abs(curve[0][1])<.25,(dc,curve)
        hi=max(v for _,v,_ in step)
        lo=min(v for _,v,_ in step)
        t=max(t for t,v,_ in step if t<325e-6 and abs(v-10)>.001)-5e-6
        assert hi<10.01 and lo>-5.01 and t<300e-6
        print(f'{load:g} ohm, {cap*1e9:g} nF / peak plateau error {err*1e6:.1f} uV, 1024 Hz {curve[0][1]:.3f} dB, 32 kHz {curve[-1][1]:.2f} dB')
        print(f'  0 / 10 / 0 / -5 / 5 V, jack extrema {lo:.6f} to {hi:.6f} V, last rise error >1 mV at {t*1e6:.1f} us')
    print('Model only. Excludes real converter linearity, board noise, fault energy, reference drift, power sequencing and layout.')


if __name__=='__main__':
    if not __debug__: raise SystemExit('Run without -O')
    parser=argparse.ArgumentParser()
    parser.add_argument('--ti-model',type=Path,help='Optional TI SBOMA34D.ZIP for ngspice')
    args=parser.parse_args()
    front_end()
    detection()
    power()
    outputs()
    if args.ti_model:opamp(args.ti_model)
