"""Negative controls for fabrication blockers, CSV corruption and route replay.

Mutations are in memory or temporary copies; delivered CAD is never changed.
"""
from pathlib import Path
import csv,json,shutil,tempfile,unittest
from unittest.mock import patch
import pcbnew as p
import check_manufacturing as m
import check_pcba
import route_crossings as crossing
import layout_constraints

ROOT=Path(__file__).resolve().parents[1]
KEEP=[]  # KiCad SWIG objects need their native owners alive across test cases.
def load(slug):
    board=p.LoadBoard(str(ROOT/'modules'/slug/'electronics'/(slug+'.kicad_pcb')));KEEP.append(board);return board
def fp(board,ref):return next(f for f in board.GetFootprints() if f.GetReference()==ref)

class ManufacturingFailures(unittest.TestCase):
    def test_old_output_footprint_is_rejected(self):
        b=load('bongo-fury');part=fp(b,'R112')
        part.SetFPID(p.LIB_ID('Resistor_SMD','R_0805_2012Metric'))
        self.assertTrue(any('1206 0.25 W' in row[1] for row in m.inspect(b,'bongo-fury')['issues']))
    def test_wrong_pot_brackets_are_rejected(self):
        b=load('bongo-fury');pot=fp(b,'RV101')
        for pad in pot.Pads():
            if pad.GetNumber()=='':
                q=pad.GetFPRelativePosition();q.x=round((5.7 if q.x>0 else -5.7)*1e6);pad.SetFPRelativePosition(q)
        result=m.inspect(b,'bongo-fury')
        self.assertTrue(any('Alpha bracket' in row[1] for row in result['issues']))
    def test_dnp_paste_is_rejected(self):
        b=load('bongo-fury')
        for pad in fp(b,'D304').Pads():
            layers=pad.GetLayerSet();layers.AddLayer(p.B_Paste);pad.SetLayerSet(layers)
        self.assertTrue(any('paste aperture' in row[1] for row in m.inspect(b,'bongo-fury')['issues']))
    def test_accidental_front_smt_is_rejected(self):
        b=load('bongo-fury');part=fp(b,'R101');part.Flip(part.GetPosition(),False)
        self.assertTrue(any('bottom only' in row[1] for row in m.inspect(b,'bongo-fury')['issues']))

class PlacementFailures(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name)/'module';self.root.mkdir()
        slug='beat-freqs';original=ROOT/'modules'/slug
        for folder in ('electronics','validation','output'):(self.root/folder).mkdir()
        shutil.copyfile(original/'electronics'/(slug+'.kicad_pcb'),self.root/'electronics'/(slug+'.kicad_pcb'))
        shutil.copyfile(original/'validation/pcba-readiness.json',self.root/'validation/pcba-readiness.json')
        shutil.copytree(original/'output/pcba',self.root/'output/pcba')
        folder=self.root.parent/'production/boards'/slug
        folder.mkdir(parents=True)
        for f in (ROOT/'production/boards'/slug).glob('*.csv'):shutil.copyfile(f,folder/f.name)
        self.file=folder/f'{slug}-CPL.csv'
    def tearDown(self):self.tmp.cleanup()
    def corrupt(self,change):
        rows=check_pcba.rows(self.file);change(rows)
        with self.file.open('w',newline='') as stream:
            writer=csv.DictWriter(stream,fieldnames=rows[0].keys());writer.writeheader();writer.writerows(rows)
        with self.assertRaises(AssertionError):check_pcba.check('beat-freqs',self.root,write=False)
    def test_missing_placement(self):self.corrupt(lambda rows:rows.pop())
    def test_mirrored_bottom_x(self):self.corrupt(lambda rows:rows[0].update({'Mid X':str(-float(rows[0]['Mid X']))}))
    def test_wrong_rotation(self):self.corrupt(lambda rows:rows[0].update({'Rotation':str((float(rows[0]['Rotation'])+90)%360)}))

class ClockReplay(unittest.TestCase):
    def test_reviewed_crossing_is_replayable_and_idempotent(self):
        b=load('choral-generator');ses=ROOT/'modules/choral-generator/electronics/choral-generator.ses'
        self.assertEqual(crossing.apply(b,'choral-generator',ses),[])
        kept=[]
        for t in list(b.GetTracks()):
            if isinstance(t,p.PCB_VIA):
                if t.GetNetname()=='CH3_CLK2' and crossing.xy(t.GetPosition())==(98.6,115.1):b.Remove(t);kept.append(t)
            elif t.GetNetname()=='CH3_CLKBUF' and {crossing.xy(t.GetStart()),crossing.xy(t.GetEnd())}=={(96.975,116.98),(99.8326,116.98)}:b.Remove(t);kept.append(t)
            elif t.GetNetname()=='CH3_CLK2' and {crossing.xy(t.GetStart()),crossing.xy(t.GetEnd())}=={(98.6,115.1),(98.6,119.9)}:t.SetLayer(p.B_Cu)
        self.assertEqual(len(kept),2)
        self.assertEqual(len(crossing.apply(b,'choral-generator',ses)),3)
        self.assertEqual(crossing.apply(b,'choral-generator',ses),[])
    def test_changed_router_session_is_rejected(self):
        with tempfile.NamedTemporaryFile() as temp:
            temp.write(b'new router session');temp.flush()
            with self.assertRaises(AssertionError):crossing.apply(load('choral-generator'),'choral-generator',Path(temp.name))

class BypassPlaneOverride(unittest.TestCase):
    def test_saved_thermal_cleanup_cannot_disconnect_bypass_ground(self):
        slug='bongo-fury';b=load(slug)
        removed=list(b.GetTracks())
        KEEP.extend(removed)
        for track in removed:b.Remove(track)
        spec=json.loads((ROOT/'modules'/slug/'layout-constraints.json').read_text())
        ref=spec['bypass_connections'][0]['capacitor']
        ground=next(pad for pad in fp(b,ref).Pads() if pad.GetNetname()=='GND')
        spec.setdefault('pad_zone_connections',{}).setdefault(ref,{})[ground.GetNumber()]=int(p.ZONE_CONNECTION_NONE)
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);(root/'modules'/slug).mkdir(parents=True)
            (root/'modules'/slug/'layout-constraints.json').write_text(json.dumps(spec))
            with patch.object(layout_constraints,'ROOT',root):
                with self.assertRaisesRegex(AssertionError,'Keep bypass ground'):
                    layout_constraints.apply_constraints(b,slug)

if __name__=='__main__':unittest.main()
