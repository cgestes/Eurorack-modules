"""Add solder mask openings, ground fills and unambiguous power marking."""
from pathlib import Path
import json
import pcbnew as p
from build_pcb import customs,pos,v
from design import BOARD
ROOT=Path(__file__).resolve().parents[1]
file=ROOT/'electronics/bongo-fury.kicad_pcb'
project=file.with_suffix('.kicad_pro');project_bytes=project.read_bytes()
customs()
b=p.LoadBoard(str(file))
minimum=json.loads(project_bytes)['board']['design_settings']['rules']['min_track_width']
for track in b.GetTracks():
    if not isinstance(track,p.PCB_VIA) and track.GetWidth()<p.FromMM(minimum):
        assert not track.IsLocked(),'Review an undersized fixed local track'
        track.SetWidth(p.FromMM(minimum))
for drawing in b.GetDrawings():
    if isinstance(drawing,p.PCB_TEXT) and drawing.GetText()=='-12V RED':drawing.SetPosition(pos(27.5,8.2))
    if isinstance(drawing,p.PCB_TEXT) and drawing.GetText()=='BONGO FURY / A0':drawing.SetPosition(pos(20.15,117.5))
    if isinstance(drawing,p.PCB_TEXT) and drawing.GetText()=='MODUL.ARCORE':drawing.SetPosition(pos(20.15,119.1))
removed_zones=list(b.Zones())
for zone in removed_zones:b.Remove(zone)
for layer in (p.F_Cu,p.B_Cu):
    z=p.ZONE(b);z.SetLayer(layer);z.SetNetCode(b.FindNet('GND').GetNetCode())
    z.SetLocalClearance(p.FromMM(.25));z.SetThermalReliefGap(p.FromMM(.3));z.SetThermalReliefSpokeWidth(p.FromMM(.3));z.SetPadConnection(p.ZONE_CONNECTION_THERMAL)
    z.SetMinThickness(p.FromMM(.25))
    x,y,w,h=BOARD
    poly=z.Outline();poly.NewOutline()
    for xx,yy in ((x+.4,y+.4),(x+w-.4,y+.4),(x+w-.4,y+h-.4),(x+.4,y+h-.4)):
        vtx=pos(xx,yy);poly.Append(vtx.x,vtx.y)
    b.Add(z)
# Label the actual pin-1 end on the rear, outside the header body.
j=next(f for f in b.GetFootprints() if f.GetReference()=='J1')
pin=next(a for a in j.Pads() if a.GetNumber()=='1')
print('Power pin 1 board position mm:',p.ToMM(pin.GetPosition().x)-60,p.ToMM(pin.GetPosition().y)-40)
# Explicit mask apertures on all soldered through-hole contacts.
for f in b.GetFootprints():
    for pad in f.Pads():
        if pad.GetAttribute() in (p.PAD_ATTRIB_PTH,p.PAD_ATTRIB_NPTH):
            layers=p.LSET.AllCuMask();layers.AddLayer(p.F_Mask);layers.AddLayer(p.B_Mask);pad.SetLayerSet(layers)
p.SaveBoard(str(file),b)
project.write_bytes(project_bytes)
file.write_text(file.read_text().replace('(layers "*.Cu")','(layers "*.Cu" "*.Mask")'))
print('Mask openings and two GND zones added; refill with KiCad CLI.')
