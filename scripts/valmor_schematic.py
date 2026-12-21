"""Connected native schematic for the Valmorification servo and steering core.

Coordinates affect presentation only. The independent exported-netlist check
must confirm all named pin nets after regeneration.
"""
import cad_schema as s


def draw(sheet,circuit,blocks):
    positions={('R10',1):(30.48,157.48,0),('R11',1):(48.26,134.62,90),
               ('R12',1):(106.68,132.08,90),('R13',1):(81.28,177.8,90),
               ('R14',1):(48.26,116.84,90),('C1',1):(106.68,177.8,90),
               ('U1',1):(81.28,132.08,0),('U1',2):(355.6,73.66,0),
               ('C2',1):(355.6,50.8,90),
               **{(f'Q{i}',1):(139.7+(i-1)*50.8,114.3,0) for i in range(1,5)}}
    pins={}
    for u in blocks:
        ref=u['ref'];part=circuit.parts[ref];x,y,angle=positions[ref,u['unit']]
        pp=sheet.symbol(u['lib'],ref,part['value'],x,y,u['nets'],part['footprint'],unit=u['unit'],
                        angle=angle,desc=part['description'],dnp=part['dnp'],auto_labels=False,
                        property_dx=10 if ref.startswith('Q') else 0)
        for pin,at in pp.items():pins[ref,pin]=at
    def wire(*points):
        for a,z in zip(points,points[1:]):
            assert a!=z
            sheet.items.append(f'(wire (pts (xy {a[0]} {a[1]}) (xy {z[0]} {z[1]})) (stroke (width 0) (type default)) (uuid {s.q(sheet.unique())}))')
    def label(net,at):
        sheet.items.append(f'(global_label {s.q(net)} (at {at[0]} {at[1]} 0) (shape input) (effects (font (size 1 1)) (justify left bottom)) (uuid {s.q(sheet.unique())}))')
    def junction(at):
        sheet.items.append(f'(junction (at {at[0]} {at[1]}) (diameter 0) (color 0 0 0 0) (uuid {s.q(sheet.unique())}))')
    # Servo input and positive feedback.
    wire((20.32,134.62),(30.48,134.62),pins['R11','1']);label('GATE',(20.32,134.62))
    wire((30.48,134.62),pins['R10','1']);junction((30.48,134.62))
    wire(pins['R10','2'],(30.48,168.91));label('GND',(30.48,168.91))
    wire(pins['R11','2'],(68.58,134.62),pins['U1','2']);junction((68.58,134.62))
    wire((30.48,116.84),pins['R14','1']);label('ENV',(30.48,116.84))
    wire(pins['R14','2'],(66.04,116.84),(66.04,129.54),pins['U1','3']);label('SERVO_P',(66.04,116.84))
    wire(pins['U1','1'],(95.25,132.08),pins['R12','1']);label('SERVO',(95.25,132.08));junction((95.25,132.08))
    wire(pins['R12','2'],(121.92,132.08),(121.92,139.7));label('DRIVE',(121.92,139.7))
    # Compensation is drawn as a visible series R-C feedback path.
    wire((68.58,134.62),(68.58,177.8),pins['R13','1']);label('SERVO_N',(68.58,177.8))
    wire(pins['R13','2'],pins['C1','1']);label('COMPENSATION',pins['R13','2'])
    wire((95.25,132.08),(95.25,165.1),(116.84,165.1),(116.84,177.8),pins['C1','2'])
    # Common emitter bus and the two distinct collector destinations.
    bus=[(121.92,139.7)]+[(pins[f'Q{i}','2'][0],139.7) for i in range(1,5)]
    wire(*bus)
    for i in range(1,5):
        e=pins[f'Q{i}','2'];wire(e,(e[0],139.7))
        if i<4:junction((e[0],139.7))
        base=pins[f'Q{i}','1'];at=(round(base[0]-10.16,5),base[1]);wire(at,base)
        label(circuit.parts[f'Q{i}']['pins']['1'],at)
    a,z=pins['Q1','3'],pins['Q2','3'];wire(a,(a[0],96.52),(z[0],96.52),z);label('GND',(a[0],96.52))
    a,z=pins['Q3','3'],pins['Q4','3'];wire(a,(a[0],76.2),(z[0],76.2),(335.28,76.2),pins['U1','6'])
    wire(z,(z[0],76.2));junction((z[0],76.2));label('INT_SUM',(a[0],76.2))
    wire((340.36,71.12),pins['U1','5']);label('GND',(340.36,71.12))
    wire((335.28,76.2),(335.28,50.8),pins['C2','1']);junction((335.28,76.2))
    wire(pins['C2','2'],(381,50.8),(381,73.66));wire(pins['U1','7'],(381,73.66),(393.7,73.66))
    junction((381,73.66));label('ENV',(393.7,73.66))
    sheet.note('SERVO / SLOPE CONTROL',20,90,1.5)
    sheet.note('Q1/Q2 DIVERT CURRENT TO GROUND',132,88,1.2)
    sheet.note('Q3/Q4 DRIVE THE INTEGRATOR',240,64,1.2)
    sheet.note('Q1/Q3: BC857 PNP. Q2/Q4: BC847 NPN. SOT-23: 1 B, 2 E, 3 C.',20,205,1.4)
    sheet.note('Rising ENV: Q4 sinks; Q2 diverts. Falling ENV: Q3 sources; Q1 diverts.',20,215,1.2)
    sheet.note('FREQ up: faster. RISE up: longer rise. FALL up: longer fall. Verify on the physical prototype.',20,225,1.2)
    sheet.note('Source: NLC build/BOM pp. 4-5. Corrected after independent review; A0 initially had all four types reversed.',20,238,1.1)
