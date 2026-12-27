"""Functional logic checks from exported KiCad nets, independent of placement.

Ideal event-delayed gates and flip-flops check divider ratios, output edge
polarity and recovery from each local digital state. They do not model analogue
thresholds, metastability, propagation spread, signal loading or the physical
module's maximum frequency.
"""
from collections import defaultdict
from pathlib import Path
import hashlib,heapq,itertools,json,statistics,xml.etree.ElementTree as ET

ROOT=Path(__file__).resolve().parents[1]

def read(slug):
    file=ROOT/'modules'/slug/'electronics'/(slug+'.net');xml=ET.parse(file).getroot()
    pins=defaultdict(dict)
    for net in xml.findall('./nets/net'):
        for node in net.findall('node'):pins[node.attrib['ref']][int(node.attrib['pin']) if node.attrib['pin'].isdigit() else node.attrib['pin']]=net.attrib['name']
    return file,{c.attrib['ref']:c.findtext('value') for c in xml.findall('./components/comp')},pins

def dividers():
    file,values,pins=read('divide-and-conquer')
    ffs=[];gates=[]
    for ref,value in values.items():
        p=pins[ref]
        if value.startswith('CD4013B'):
            for unit,ps in [(1,(3,5,1,2,4,6)),(2,(11,9,13,12,10,8))]:
                ffs.append((ref,unit,*(p[n] for n in ps)))
        elif value.startswith('CD4070B'):
            for a,b,o in ((1,2,3),(5,6,4),(8,9,10),(12,13,11)):gates.append((p[a],p[b],p[o]))
    results=[]
    for clock,expected,refs in [('IN3_CLK',{'DIV1_5':1.5,'DIV3':3},[('U5',1),('U5',2)]),
      ('IN5_CLK',{'DIV2_5':2.5,'DIV5':5},[('U6',1),('U6',2),('U7',1)]),
      ('IN7_CLK',{'DIV3_5':3.5,'DIV7':7},[('U7',2),('U8',1),('U8',2)])]:
        state_results=[]
        for bits in itertools.product((0,1),repeat=len(refs)):
            state=defaultdict(int,{'GND':0,'+12V':1});rises=defaultdict(list)
            for ref,unit,c,d,q,nq,r,s in ffs:
                v=bits[refs.index((ref,unit))] if (ref,unit) in refs else 0
                state[q]=v;state[nq]=1-v
            for a,b,o in gates:state[o]=state[a]^state[b]
            queue=[];serial=itertools.count()
            def push(time,updates):heapq.heappush(queue,(time,next(serial),updates))
            for tick in range(1,841):push(tick*1000,{clock:tick%2})
            while queue:
                t,_,updates=heapq.heappop(queue);before=dict(state)
                state.update(updates)
                for net in expected:
                    if t>40000 and state[net] and not before.get(net,0):rises[net].append(t)
                for a,b,o in gates:
                    val=state[a]^state[b]
                    if val!=state[o]:push(t+2,{o:val})
                for ref,unit,c,d,q,nq,r,s in ffs:
                    assert not state[r] and not state[s],(ref,unit,'unexpected active set/reset')
                    if state[c] and not before.get(c,0):push(t+3,{q:state[d],nq:1-state[d]})
                assert t<850000,'Oscillation without an input clock'
            measured={}
            for net,ratio in expected.items():
                edges=rises[net];assert len(edges)>40,(clock,bits,net,'stopped')
                periods=[b-a for a,b in zip(edges,edges[1:])]
                # Fractional dividers can alternate pulse spacing while their
                # average frequency remains the specified rational ratio.
                got=(edges[-1]-edges[0])/(len(edges)-1)/2000
                assert abs(got-ratio)<.015,(clock,bits,net,got,ratio)
                # Odd ticks raise the clock, even ticks lower it. A ratio test
                # alone passes when the feedback XOR is taken from /Q instead
                # of Q, which moves every output gate half a clock late.
                polarity={'rising' if t//1000%2 else 'falling' for t in edges}
                if ratio==int(ratio):assert polarity=={'rising'},(clock,bits,net,'output must rise with its input clock',polarity)
                measured[net]={'output_rises_on_clock_edge':sorted(polarity),'mean_division':round(got,6),'minimum_period_ticks':min(periods),'maximum_period_ticks':max(periods)}
            state_results.append({'initial_bits':bits,'outputs':measured})
        results.append({'clock':clock,'all_local_initial_states_tested':len(state_results),'states':state_results})
    return {'native_netlist_sha256':hashlib.sha256(file.read_bytes()).hexdigest(),'odd_dividers':results,
            'model':'Ideal event-delayed XOR and D flip-flops; clock period 2000 arbitrary units, XOR delay 2, flip-flop delay 3.',
            'hardware_verified':False}

def capture(slug):
    file,values,pins=read(slug);d=json.loads((ROOT/'modules'/slug/'design.json').read_text())
    native_power={(n.attrib['ref'],n.attrib['pin']) for n in ET.parse(file).getroot().findall('./nets/net/node') if n.attrib.get('pintype')=='power_in'}
    checked=0
    for ref,part in d['parts'].items():
        assert values[ref]==part['value'],(slug,ref,'value')
        for rail,pin in part.get('supply_pins',{}).items():
            assert (ref,pin) in native_power and part['pins'][pin]==rail,(slug,ref,pin,'not a native supply pin')
        for pin,net in part['pins'].items():
            if net is None:continue
            key=int(pin) if pin.isdigit() else pin
            assert pins[ref].get(key)==net,(slug,ref,pin,net,pins[ref].get(key));checked+=1
    return {'native_netlist_sha256':hashlib.sha256(file.read_bytes()).hexdigest(),'connected_pins_checked':checked,'components':len(values)}

def static_logic():
    result={}
    file,values,p=read('beat-freqs');countpins=(3,2,6,7)
    banks=[('U4',1,0,1,2),('U4',2,1,2,3),('U5',1,2,3,0),('U5',2,3,0,1)]
    for ref,unit,e,a,b in banks:
        inp=(1,2,3) if unit==1 else (15,14,13)
        for pin,bit in zip(inp,(e,a,b)):assert p[ref][pin]==p['U3'][countpins[bit]],(ref,pin)
    assert all(p['U3'][n]=='GND' for n in (1,9,10,14,15)) and p['U3'][11]=='+12V'
    # Enumerate the decoded states and follow each native decoder output to
    # its actual output transistor, independently of generated net names.
    for count in range(16):
        state={p['U3'][pin]:(count>>bit)&1 for bit,pin in enumerate(countpins)}
        for bank,(ref,unit,e,a,b) in enumerate(banks):
            ins=(1,2,3) if unit==1 else (15,14,13);outs=(4,5,6,7) if unit==1 else (12,11,10,9)
            selected=state[p[ref][ins[1]]]+2*state[p[ref][ins[2]]]
            for j,pin in enumerate(outs):
                assert p['Q'+str(bank*4+j+1)][1]==p[ref][pin]
                actual=int(not state[p[ref][ins[0]]] and selected==j)
                expected=int(not ((count>>e)&1) and (((count>>a)&1)+2*((count>>b)&1))==j)
                assert actual==expected
    result['beat-freqs']={'counter_states_checked':16,'source_decoder_pin_map_matches':True,'unused_preset_inputs_held_low':True}
    file,values,p=read('bindubba')
    for own,other,low in [('U10','U11',(14,2)),('U11','U10',(2,14))]:
        for dest,source in [(4,(own,low[0])),(12,(own,low[1])),(13,(other,6)),(3,(other,11))]:
            assert p[own][dest]==p[source[0]][source[1]],(own,dest,'preset mapping')
        assert p[own][5]=='GND' and p[own][9]=='+12V'
    for row in range(4):
        for col in range(4):
            state={'GND':0,'+12V':1,p['U10'][6]:col&1,p['U10'][11]:(col>>1)&1,p['U11'][6]:row&1,p['U11'][11]:(row>>1)&1}
            for ref in ('U12','U13'):
                address=state[p[ref][10]]+2*state[p[ref][9]]
                assert p[ref][3]=='+12V' and all(p[ref][n]=='GND' for n in (6,7,8))
                for j,pin in enumerate((1,5,2,4)):state[p[ref][pin]]=int(j==address)
            for ref in ('U14','U15','U16','U17'):
                for a,b,out in ((1,2,3),(5,6,4),(8,9,10),(12,13,11)):state[p[ref][out]]=state[p[ref][a]]&state[p[ref][b]]
            active=[n for n in range(1,17) if state[p['Q'+str(n)][1]]]
            assert active==[row*4+col+1],(row,col,active)
    # Grounding these switch contacts loads the slew transistors when unpatched.
    for ref in ('J31','J32'):assert p[ref]['TN'].startswith('unconnected-'),(ref,'slew CV switch contact must stay open')
    result['bindubba']={'slew_cv_switch_contacts_open':True,'row_column_states_checked':16,'one_correct_gate_per_step':True,'source_asymmetric_preset_map_matches':True}
    file,values,p=read('divide-and-conquer')
    for n,pin in enumerate((12,11,9,6,5,4,3),1):assert p['Q'+str(n)][1]==p['U3'][pin]
    assert p['U4'][3]==p['U3'][3] and p['U4'][5]==p['U4'][2] and p['Q8'][1]==p['U4'][1]
    assert all(p['U4'][n]=='GND' for n in (4,6,8,9,10,11))
    for ref in ('J11','J12','J13'):assert p[ref]['TN']==p['J10']['T']
    result['divide-and-conquer']={'binary_chain_pin_mapping_matches_div2_through_div256':True,'three_input_normals_verified':True,'unused_flip_flop_inputs_held_low':True}
    return result

if __name__=='__main__':
    results={'capture':{slug:capture(slug) for slug in ('beat-freqs','bindubba','divide-and-conquer')},
             'static_function_checks':static_logic(),'divider_simulation':dividers(),'hardware_verified':False}
    out=ROOT/'validation/rhythm-logic.json';out.write_text(json.dumps(results,indent=2)+'\n')
    print('Native capture, decoder/gate mapping, jack normals, odd-divider ratios and integer-output edge polarity passed; all 20 local divider starting states tested.')
