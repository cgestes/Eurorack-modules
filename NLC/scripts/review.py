"""BOMs, 1:1 fit drawings and the self-contained collection review page."""
from pathlib import Path
from collections import defaultdict
import base64,csv,html,json,sys
from reportlab.pdfgen import canvas
from reportlab.lib.units import mm
from reportlab.lib.pagesizes import A4,A3,landscape
from reportlab.lib.utils import ImageReader
from PIL import Image
from panel import holes
from assembly_data import load as load_design
from assembly_parts import selection,manual
ROOT=Path(__file__).resolve().parents[1]
SLUGS=[m['id'] for m in json.loads((ROOT/'collection.json').read_text())['modules'] if m['implementation_exists']]

def note(p,slug=''):
    k,v=p['kind'],p['value']
    if p.get('dnp'):return 'Do not fit in A0. Copper/mask retained for the option; no paste apertures. Hand-fit only if deliberately enabling the option.'
    if k=='R' and p.get('power_rating_w'):
        return ('1%, 1206, '+str(p['power_rating_w'])+' W. UNI-ROYAL '+p['manufacturer_part_number']+
                '; output series resistor. 0.1604 W ground-short bound at 12.6 V / 990 ohm; '+
                'derate above 70 C (0.2059 W available at 85 C). Qualify driver/board temperature; '+
                'do not substitute ordinary 0805 or 0402 parts.')
    if k=='LOGIC':
        if p.get('manual_smd'):return 'TI '+v+'; exact SO-16-208mil package in Footprint column. 4000B CMOS on protected +12 V; do not substitute 74HC logic. Hand-solder AFTER bottom SMT reflow (no stencil paste on pads; user-sourced e.g. Mouser 595-CD40193BNSR).'
        return 'TI '+v+'; exact package in Footprint column. 4000B CMOS on protected +12 V; do not substitute 74HC logic. Pin 1 and package width matter.'
    if k=='VACTROL':return 'Advanced Photonix NSL-32, LED pads 1 anode / 2 cathode; LDR 3/4. Hand-solder AFTER reflow and board cleaning; no reflow. Lead solder limit 260 C / 3 s. CdS photocell: commercial compliance requires separate review. Form leads to Luna_NSL-32 footprint (3.81 mm LED pitch versus nominal 3.30 mm). Verify actual slew range; 470n may need reducing to 100n as NLC describes.'
    if k=='R':
        if v in ('68M','100M'):return 'Locked Yageo 5% high-ohm, 0805, 0.125 W. Clean and dry high-impedance nodes using a qualified process before manual controls are fitted; no blanket ultrasonic-cleaning instruction.'
        if v in ('4M7','6M8','10M'):return '1%, 0805, >=0.125 W. Clean flux thoroughly for high-impedance nodes.'
        return '1%, 0805, >=0.125 W.'
    if k=='C' and v=='470n':return 'Nonpolar 470n X7R MLCC, >=25 V; starting slew capacitor value. NLC suggests 100n if the selected vactrol makes slew excessive. Check effective capacitance under bias.'
    if k=='C':
        if v.startswith('10u'):return 'Murata GRM21BR61H106KE43L (JLCPCB Basic): nonpolar 10uF 50 V X5R 0805. Effective capacitance, leakage and timing must be measured, especially Sloth; no automatic equivalent substitutions.'
        if v.startswith('1u'):return 'Samsung CL21B105KBFNNNE (JLCPCB Basic): nonpolar 1uF 50 V X7R 0805.'
        if v=='10n':return 'Locked YAGEO CC0805JKNPO9BN103: 10nF 50 V NP0/C0G, 0805; Bongo trigger-edge coupling capacitors.'
        if 'C0G' in v:return 'C0G/NP0, >=25 V (50 V typical), 0805.'
        return 'Nonpolar MLCC, >=25 V X7R, 0805.'
    if k=='JACK':
        return ('Thonk PJ301M-12; 9 mm seat. Seat directly on PCB; no pot-height spacer.' if slug in ('lets-splosh','beat-freqs','divide-and-conquer') else
                'Thonk PJ301M-12; nominal 1 mm insulating spacer to match 10 mm pot seat. With 1.6 mm PCB, nominal pin protrusion is 0.9 mm; dry-fit and qualify solder joints before a batch.')
    if k=='POT':
        if p['footprint'].endswith('A4729'):return 'Alpha RD901F-40-15K-B100K, Tayda A-4729; 6 mm T18 spline; use knobs at most 10 mm diameter, or bare splined shafts. Seat height 10 mm.'
        if v=='B10k':return 'Alpha RD901F vertical 9 mm, linear 10k, 6.35 mm shaft (Tayda A-1847 or equivalent). Verify footprint.'
        return 'Alpha RD901F-40-15R1-B100K-00D, Tayda A-1848; linear 100k, 6.35 mm shaft. Seat height 10 mm.'
    if k=='SWITCH':return 'Tayda '+('A-5108 MTS-103' if v=='ON-OFF-ON' else 'A-4567 MTS-102')+'; 4.7 mm pitch, M6 bushing; nominal 0.5 mm spacer.'
    if k=='TRIM':return 'Bourns 3296W vertical, rear access; pin 2 wiper. Adjustment required.'
    if k=='BBD':return 'Coolaudio V3207D DIP-8; rear ASSMANN A 08-LC-TT socket (separate hardware BOM row). Pin 1 GND, pin 5 +5V. Dry-fit selected socket; no wide-flange substitutions. Insert IC after soldering/cleaning.'
    if k=='BILED':return 'Two-lead antiparallel red/green 5 mm LED, NOT a three-lead common-anode/cathode part.'
    if k=='LED5':return '5 mm diffused red LED; nonlinear circuit element. Forward characteristic affects tuning; cathode to pad 1.'
    if k=='LED3':
        if slug=='lets-splosh':return '3 mm SUPERBRIGHT / high-efficiency red LED (10k drive); ALL 16 LEDs: cathode to pad 1, anode to pad 2. Negative indication is wired in the copper; do not reverse the component.'
        return '3 mm diffused red; pad 1 cathode, pad 2 anode.'
    if k=='Z':return v+' / '+('5.1' if v=='BZT52B5V1' else '4.7')+' V Zener in SOD-123, pad 1 cathode. Do not mix with 1N4148W.'
    if k=='D':return v+'; SOD-123; pad 1 cathode.'
    if k=='BJT':return v+(' (PNP)' if v=='BC857' else ' (NPN)')+', SOT-23: 1 B, 2 E, 3 C.'
    if k=='JFET':return 'MMBFJ309LT1G SOT-23: 1 D, 2 S, 3 G; do not substitute a different pinout.'
    if k=='POWER':return 'Unshrouded 2x5 / 2.54 mm header, rear mount. Cable red stripe at pins 1/2: -12V; verify orientation. Boxed IDC headers do not fit this footprint.' if 'UNSHROUDED' in v else 'Keyed IDC 2x5 / 2.54 mm. Cable red stripe at pin 1: -12V.'
    if k=='SCHOTTKY':return 'B5819W SL (JLCPCB Basic) 40 V / 1 A, SOD-123, drop-in for 0.5 A MBR0540; series reverse-polarity protection, pad 1 cathode.' if v=='MBR0540' else 'SS14 40 V / 1 A, SMA / DO-214AC, series reverse-polarity protection.'
    if k=='REG':return 'L78L05 SO-8 pinout; not a 7805 TO-220 or a 78L05 SOT-89.'
    if k=='TP':return 'Bare copper test pad; no component to buy.'
    if k in ('TL072','TL074'):return 'Genuine JFET-input device; locked manufacturer/MPN and package in BOM. Do not substitute TL07xH or a generic compatible op-amp. Pin 1 matters.'
    return 'Exact package in Footprint column; orient by pin 1.'

def bom(d):
    root=ROOT/'modules'/d['slug'];groups=defaultdict(list)
    for ref,p in d['parts'].items():
        value='PJ301M-12' if p['kind']=='JACK' else p['value']
        chosen=selection(p) or manual(p,d['slug'])
        groups[(value,p['footprint'],p['dnp'],note(p,d['slug']),chosen['manufacturer'],chosen['mpn'],chosen.get('lcsc',''),chosen.get('supplier_code',''),chosen.get('assembly','Bottom SMT'))].append(ref)
    with (root/'bom.csv').open('w',newline='') as f:
        w=csv.writer(f);w.writerow(['References','Quantity','Value','Footprint','Fit A0','Notes','Manufacturer','MPN','LCSC Part #','Supplier code','Assembly'])
        for (value,fp,dnp,n,mfr,mpn,lcsc,code,assembly),refs in sorted(groups.items()):w.writerow([','.join(sorted(refs)),len(refs),value,fp,'NO' if dnp else 'YES',n,mfr,mpn,lcsc,code,'DNP' if dnp else assembly])
    with (root/'control-map.csv').open('w',newline='') as f:
        w=csv.writer(f);w.writerow(['Reference','Type','Label','X mm','Y mm','Hole mm','PCB rotation degrees','Lever up','Lever centre','Lever down'])
        for c in d['controls']:w.writerow([c['ref'],c['kind'],c['label'],c['x'],c['y'],c['hole'],c.get('rotation',0),c.get('up_label',''),c.get('centre_label',''),c.get('down_label','')])

def fit(d):
    root=ROOT/'modules'/d['slug'];w,h=d['width'],d['height'];paper=A3 if w>120 else A4
    c=canvas.Canvas(str(root/'output/pdf/panel-fit-check.pdf'),pagesize=landscape(paper))
    c.setTitle(d['name']+' / 1:1 fit check')
    if paper==A3:c.translate(39*mm,43.5*mm)
    def heading(sub):
        c.setFont('Helvetica-Bold',17);c.drawString(18*mm,192*mm,d['name']+' / '+str(d['hp'])+' HP')
        c.setFont('Helvetica',10);c.drawString(18*mm,183*mm,sub)
    heading('A0 prototype. '+('A3' if paper==A3 else 'A4')+' landscape, print at 100%, no fit-to-page. Verify the 100 mm scale.')
    bx,by=20,38;c.setLineWidth(.2*mm);c.rect(bx*mm,by*mm,w*mm,h*mm)
    for name,x,y,a,b in holes(d):
        c.roundRect((bx+x-a/2)*mm,(by+h-y-b/2)*mm,a*mm,b*mm,min(a,b)/2*mm)
        c.line((bx+x-1)*mm,(by+h-y)*mm,(bx+x+1)*mm,(by+h-y)*mm)
        c.line((bx+x)*mm,(by+h-y-1)*mm,(bx+x)*mm,(by+h-y+1)*mm)
    c.drawImage(ImageReader(str(root/'preview/panel-bare.png')),(bx+w+18)*mm,by*mm,width=w*mm,height=h*mm)
    c.setFont('Helvetica',8);c.drawString(bx*mm,33*mm,f'{w:.2f} x {h:.2f} mm / 1.60 mm FR-4')
    c.drawString((bx+w+18)*mm,(30 if d['hp']==4 else 33)*mm,'Artwork / illustrative finish')
    c.line(20*mm,24*mm,120*mm,24*mm)
    for x in range(20,121,10):c.line(x*mm,22*mm,x*mm,26*mm)
    c.drawString(54*mm,18*mm,'100 mm scale')
    c.drawString(138*mm,23*mm,'Dry fit real controls, washers, knobs and rail hardware before soldering.')
    c.drawString(138*mm,18*mm,'Own paired PCB/panel; not a replacement panel for an NLC PCB.')
    c.showPage()
    if paper==A3:c.translate(0,43.5*mm)
    heading('Aperture centres / front view / origin at the upper-left corner / millimetres')
    entries=holes(d)
    for i,(ref,x,y,a,b) in enumerate(entries):
        col=i//24;row=i%24;xx=20+col*128;yy=167-row*5.2
        c.setFont('Helvetica',8)
        for dx,t in zip((0,35,60,85),(ref,f'X {x:.2f}',f'Y {y:.2f}',f'{a:.2f} x {b:.2f}')):c.drawString((xx+dx)*mm,yy*mm,t)
    c.setFont('Helvetica',9)
    notes=[f'PCB: {d["board"][2]:.2f} x {d["board"][3]:.2f} mm, starts at panel ({d["board"][0]:.2f}, {d["board"][1]:.2f}). Controls on front; small parts on rear.',
        'Nominal heights: pot 10 mm, jack 9 mm, toggle 9.5 mm. Provide 1 mm jack / 0.5 mm toggle spacers and verify.',
        'Preview assumes 12.5 mm knobs. Remove pot locator lug if present. Fit panel nuts before soldering control pins.',
        'Use rear assembly drawing for IC orientation and trimmer access. Physical fit and electrical behaviour remain untested.']
    if d['hp']==4:
        notes[1]='Alpha A-4729 pots: 10 mm seat / 6 mm T18 spline. Thonk PJ301M-12 jacks: 9 mm seat + nominal 1 mm spacer.'
        notes[2]='Knobs: 10 mm diameter maximum. Two-column jacks: 9.9 mm pitch. Dry-fit nuts, cables and rack screws.'
        notes[3]='Rear 2x5 power header is UNSHROUDED. Red stripe goes to -12V pins 1/2. Physical fit and audio remain untested.'
    if not any(p['kind']=='POT' for p in d['parts'].values()):
        notes[1]='Thonk PJ301M-12 jacks: 9 mm seat, mounted directly on PCB; no pot-height spacers.'
        notes[2]='Fit panel nuts before soldering jack pins. Set LED height against the panel. Dry-fit rack hardware.'
    for i,t in enumerate(notes):c.drawString(20*mm,(29-5*i)*mm,t)
    c.save()

def image_data(path):
    mime='image/svg+xml' if path.suffix=='.svg' else 'image/png'
    return 'data:'+mime+';base64,'+base64.b64encode(path.read_bytes()).decode()

def collection(refresh=None):
    out=ROOT/'preview';out.mkdir(exist_ok=True);data=[];ims=[]
    for slug in SLUGS:
        root=ROOT/'modules'/slug
        d=load_design(slug)
        if refresh is None or slug in refresh:bom(d);fit(d)
        check=json.loads((root/'validation/board-checks.json').read_text())
        for kind in ('erc','pcb-drc','panel-drc'):
            report=json.loads((root/'validation'/(kind+'.json')).read_text())
            assert not ([q for sh in report['sheets'] for q in sh['violations']] if kind=='erc' else sum((report[k] for k in ('violations','unconnected_items','schematic_parity')),[])),(slug,kind)
        data.append({**{k:d[k] for k in ('slug','name','hp','width','credit','notes')},'checks':check,'assembled':image_data(root/'preview/panel-assembled.svg'),'bare':image_data(root/'preview/panel-bare.svg'),'copper':image_data(root/'preview/pcb-copper.svg')})
        im=Image.open(root/'preview/panel-assembled.png').convert('RGB');im.thumbnail((1200,900));ims.append(im)
    im=Image.new('RGB',(sum(i.width for i in ims)+(len(ims)+1)*12,924),'#272a28');x=12
    for a in ims:im.paste(a,(x,12));x+=a.width+12
    im.save(out/'collection-panels.png')
    template=(ROOT/'scripts/review.template.html').read_text();(out/'index.html').write_text(template.replace('@@DATA@@',json.dumps(data).replace('</','<\\/')))
    grouped=defaultdict(lambda:{'qty':0,'modules':defaultdict(int),'notes':set()})
    for slug in SLUGS:
        with (ROOT/'modules'/slug/'bom.csv').open() as f:
            for r in csv.DictReader(f):
                if r['Fit A0']!='YES' or r['Assembly'].startswith('Bare test pad'):continue
                value=r['Value'].replace(' / ',' ');fp=r['Footprint'].replace('Bongo:','Arcore:')
                if 'Thonkiconn' in fp:value='PJ301M-12'
                if 'Alpha_RD901F' in fp and value.startswith('B100k'):value='B100k'
                # Different assembly requirements, such as output resistor
                # power ratings, must stay separate in the shopping list.
                key=(value,fp,r['Notes'],r['Manufacturer'],r['MPN'],r['LCSC Part #'],r['Supplier code'],r['Assembly']);g=grouped[key];g['qty']+=int(r['Quantity']);g['modules'][slug]+=int(r['Quantity'])
                if r['Notes']:g['notes'].add(r['Notes'])
    with (ROOT/'collection-bom.csv').open('w',newline='') as f:
        w=csv.writer(f);w.writerow(['Value','Footprint','Total quantity','Modules','Notes','Manufacturer','MPN','LCSC Part #','Supplier code','Assembly'])
        for (value,fp,_,mfr,mpn,lcsc,code,assembly),g in sorted(grouped.items()):w.writerow([value,fp,g['qty'],'; '.join(m+':'+str(q) for m,q in g['modules'].items()),' | '.join(sorted(g['notes'])),mfr,mpn,lcsc,code,assembly])
    hardware=defaultdict(lambda:{'qty':0,'modules':[],'notes':set()})
    for slug in SLUGS:
        source=ROOT/'modules'/slug/'output/pcba/hardware.csv'
        if not source.exists():continue
        with source.open(encoding='utf-8-sig',newline='') as f:
            for row in csv.DictReader(f):
                g=hardware[(row['Item'],row['MPN or specification'])];g['qty']+=int(row['Quantity'])
                g['modules'].append(slug+':'+row['Quantity']);g['notes'].add(row['Notes'])
    with (ROOT/'collection-hardware.csv').open('w',newline='') as f:
        w=csv.writer(f);w.writerow(['Item','Total quantity','MPN or specification','Modules','Notes'])
        for (item,spec),g in sorted(hardware.items()):w.writerow([item,g['qty'],spec,'; '.join(g['modules']),' | '.join(sorted(g['notes']))])
    print('BOMs, fit sheets, collection preview and combined BOM written.')

if __name__=='__main__':collection(set(sys.argv[1:]) if len(sys.argv)>1 else None)
