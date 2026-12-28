"""Export bottom-only JLCPCB A0 BOM/CPL and a separate hand-assembly list.

Run with KiCad Python after native checks and fabrication exports. This never
places an order. Vendor DFM, component matching and final placement approval
remain required; catalogue stock is not a reservation.
"""
from collections import defaultdict
from pathlib import Path
from production_files import job
import csv,hashlib,json,sys
import pcbnew as p
from assembly_data import load
from assembly_parts import selection,manual,catalog
from check_manufacturing import require
from boardkit.via_rules import require_clear

ROOT=Path(__file__).resolve().parents[1]
ROTATION_SOURCE='https://github.com/bennymeg/Fabrication-Toolkit/blob/master/plugins/process.py'
ROTATION_TABLE='https://github.com/bennymeg/Fabrication-Toolkit/blob/master/plugins/transformations.csv'

def sha(file):return hashlib.sha256(file.read_bytes()).hexdigest()
def csvfile(file,head,rows):
    with file.open('w',newline='',encoding='utf-8-sig') as f:
        w=csv.writer(f);w.writerow(head);w.writerows(rows)

def rotation(fp):
    """Fabrication Toolkit's bottom transform and standard package corrections."""
    name=str(fp.GetFPID().GetLibItemName())
    if name.startswith(('SOIC-','TSSOP-')):offset=270
    elif name=='SOT-23':offset=180
    elif name.startswith(('R_0805_','R_1206_','C_0805_','D_MiniMELF','D_SOD-123','D_SMA')):offset=0
    else:raise ValueError('Unreviewed JLCPCB orientation family: '+name)
    return (180-fp.GetOrientationDegrees()+offset)%360,offset

def export(slug):
    root=ROOT/'modules'/slug;boardfile=root/'electronics'/(slug+'.kicad_pcb')
    require(root,slug);require_clear(root,slug)
    fabrication=json.loads((root/'validation/fabrication-files.json').read_text())
    assert fabrication['electronics']['board_sha256']==sha(boardfile),'Export Gerbers first'
    report=json.loads((root/'validation/manufacturing-checks.json').read_text())
    board=p.LoadBoard(str(boardfile));fps={f.GetReference():f for f in board.GetFootprints()}
    data=load(slug);dest=root/'output/pcba';dest.mkdir(parents=True,exist_ok=True)
    smt=report['bottom_smt_references'];groups=defaultdict(list);positions=[];orientation=[]
    for ref in smt:
        part=data['parts'][ref];fp=fps[ref];choice=selection(part)
        assert choice and choice['lcsc'],(slug,ref,'Missing locked SMT part')
        assert fp.IsFlipped() and not fp.IsDNP(),ref
        assert part['value']==fp.GetValue(),(slug,ref,'Stale manifest')
        # Native absolute KiCad origin, matching the Gerber export. Do not
        # mirror bottom X; Y is inverted to Cartesian coordinates.
        x,y=p.ToMM(fp.GetPosition().x),-p.ToMM(fp.GetPosition().y)
        angle,offset=rotation(fp)
        positions.append([ref,f'{x:.6f}',f'{y:.6f}',f'{angle:.3f}','Bottom'])
        groups[(part['value'],choice['package'],choice['lcsc'],choice['manufacturer'],choice['mpn'])].append(ref)
        pin=next(a for a in fp.Pads() if a.GetNumber()=='1')
        orientation.append({'reference':ref,'mpn':choice['mpn'],'lcsc':choice['lcsc'],
            'native_angle_degrees':fp.GetOrientationDegrees(),'package_offset_degrees':offset,
            'cpl_rotation_degrees':angle,'centre_mm':[x,y],
            'native_pad_1_mm':[p.ToMM(pin.GetPosition().x),-p.ToMM(pin.GetPosition().y)],
            'pad_1_net':pin.GetNetname()})
    bom=[];sourcing=[]
    for (value,package,code,mfr,mpn),refs in sorted(groups.items()):
        bom.append([value,','.join(refs),package,code,len(refs),mfr,mpn])
        chosen=selection(data['parts'][refs[0]])
        need=2*len(refs)+5
        sourcing.append({'references':refs,'mpn':mpn,'lcsc':code,'quantity_per_board':len(refs),
                         'observed_stock':chosen['observed_stock'],'observed_at_utc':chosen['observed_at_utc'],
                         'two_boards_plus_five_spares':need,'sufficient_for_sample_allowance':chosen['observed_stock']>=need})
    order=job(slug,'electronics');order.mkdir(parents=True,exist_ok=True)
    csvfile(order/(slug+'-BOM.csv'),['Comment','Designator','Footprint','LCSC Part #','Quantity','Manufacturer','MPN'],bom)
    csvfile(order/(slug+'-CPL.csv'),['Designator','Mid X','Mid Y','Rotation','Layer'],positions)
    hand=[]
    for ref in report['manual_references']:
        part=data['parts'][ref];chosen=manual(part,slug)
        hand.append([ref,part['value'],part['footprint'],chosen['manufacturer'],chosen['mpn'],chosen['supplier_code'],chosen['assembly']])
    csvfile(dest/'manual-assembly.csv',['Reference','Value','Footprint','Manufacturer','MPN or specification','Supplier code','Process'],hand)
    hardware=[];pots=[r for r,q in data['parts'].items() if q['kind']=='POT'];jacks=[r for r,q in data['parts'].items() if q['kind']=='JACK'];switches=[r for r,q in data['parts'].items() if q['kind']=='SWITCH']
    if pots:
        hardware.append(['Jack spacers',len(jacks),'CUSTOM PJ301M-12 1.00 mm insulating spacer','; '.join(jacks),'Dry-fit: nominal 0.9 mm pin protrusion through a 1.6 mm board. Qualify solder joints before a batch.'])
        hardware.append(['Knobs',len(pots),('6 mm T18 spline; maximum OD 10 mm' if data['hp']==4 else '6.35 mm round shaft, set screw; OD 12.5 mm'),' ;'.join(pots),'Style/supplier to select; real finger clearance must be assessed.'])
    if switches:hardware.append(['Toggle spacers',len(switches),'CUSTOM M6 insulating spacer, nominal 0.50 mm','; '.join(switches),'Manual lug soldering; fit panel and verify stack before soldering.'])
    if slug=='choral-generator':hardware.append(['DIP-8 sockets',3,'ASSMANN A 08-LC-TT, 7.62 mm rows','U15; U25; U35','Maximum body 10.36 x 10.36 mm; selected socket courtyard in native PCB. No wide-flange substitutions.'])
    hardware.extend([['Jack nuts/washers',len(jacks),'PJ301M-12 matching M6 panel hardware','; '.join(jacks),'Check whether supplied with jacks; do not double-order.'],
                     ['Pot nuts/washers',len(pots),'Alpha matching M7 hardware','; '.join(pots),'Check whether supplied with pots; do not double-order.'],
                     ['Rack screws/washers',4 if data['hp']>=8 else 2,'M3 x 6 mm pan head + insulating washer','Panel','For M3 rails; adapt to the actual case thread before assembly.'],
                     ['Power ribbon',1,'10-to-16 pin Eurorack cable, red stripe wired to -12V pins 1/2','J1','Continuity-test cable; dry-fit strain relief, rear leads and rack rails.']])
    csvfile(dest/'hardware.csv',['Item','Quantity','MPN or specification','Applies to','Notes'],[r for r in hardware if r[1]])
    holds=[r for r in sourcing if not r['sufficient_for_sample_allowance']]
    receipt={'board_sha256':sha(boardfile),'parts_specification_sha256':sha(ROOT/'assembly-parts.json'),
        'side':'Bottom','smt_placements':len(smt),'manual_placements':len(hand),'dnp':report['dnp_no_paste_references'],
        'coordinate_basis':'Absolute KiCad/Gerber origin; X right, Y up. Bottom X is not mirrored.',
        'rotation_basis':{'algorithm':'(180 - native_angle + package_offset) mod 360',
            'source':ROTATION_SOURCE,'source_blob':'bc28dd36e8ba8887c091e926ebb374dcb8179927',
            'table':ROTATION_TABLE,'table_blob':'40878ad04b8f0ac427e48085c2440ea26bbd99a9',
            'vendor_part_specific_placement_approved':False},
        'sourcing':sourcing,'sourcing_holds':holds,'native_geometry_passed':True,
        'vendor_dfm_passed':False,'physical_fit_verified':False,'bench_qualified':False,
        'status':'SOURCING HOLD' if holds else 'Prepared for A0 vendor DFM and placement review; not production released',
        'files':{f.name:sha(f) for f in dest.glob('*.csv')}}
    (dest/'placement-audit.json').write_text(json.dumps(orientation,indent=2)+'\n')
    (dest/'README.md').write_text(f'''# {data['name']} — A0 bottom-side PCBA

{receipt['status']}.

From the repository root run `python3 tools/gerbers.py {slug}`. Upload the ZIP in [electronics](../../../../production/boards/{slug}/) with `{slug}-BOM.csv` and `{slug}-CPL.csv`. Order the [faceplate](../../../../production/faceplates/{slug}/) separately as a bare board.

Use **Bottom** SMT assembly, two copper layers, 1.6 mm FR-4. The electronics dimensions fit JLCPCB Economic PCBA's published single-board limits. Choose a supported finish/colour combination (green, lead-free HASL is a conservative prototype choice). No top-side placement is requested. The CPL uses the same absolute origin as the Gerbers, X right / Y up, without mirroring bottom X. Rotation applies the Fabrication Toolkit bottom transform and package corrections; confirm every IC pin 1 and diode cathode in JLCPCB's final engineering placement preview against `../pdf/assembly-B.pdf` and `placement-audit.json`.

`manual-assembly.csv` and `hardware.csv` are for hand assembly **after** reflow. DNP sites and bare test pads are excluded from the factory BOM/CPL. Leave all control holes empty at the factory. Read `../../circuit-review.md` for calibration, deviations and bench checks. A fitted panel, power cable and real rack rails must pass a dry fit. Catalogue stock was checked on 2026-12-22; recheck exact MPNs, stock and the vendor's actual attrition allowance before ordering. {'Outstanding sourcing: '+', '.join(r['mpn']+' ('+r['lcsc']+')' for r in holds)+'.' if holds else 'The observed stock covers two boards plus five spare parts per BOM line; this is not a stock reservation.'}

No order has been placed, no vendor DFM or placement preview has been approved, and no board has been bench-qualified.
''')
    receipt['files']={f.name:sha(f) for f in [*dest.iterdir(), *order.glob('*.csv')] if f.is_file()}
    (root/'validation/pcba-readiness.json').write_text(json.dumps(receipt,indent=2)+'\n')
    print(slug,len(smt),'bottom SMT;',len(holds),'sourcing holds',flush=True)

if __name__=='__main__':
    for slug in sys.argv[1:]:export(slug)
