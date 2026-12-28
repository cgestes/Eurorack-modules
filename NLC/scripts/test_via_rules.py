"""Regression tests for the solder-pad via guard. Run with KiCad Python.

Uses synthetic boards in a temporary directory; no module file is touched.
"""
from pathlib import Path
import hashlib,json,math,runpy,subprocess,sys,tempfile,unittest
import pcbnew as p
sys.path.insert(0,str(Path(__file__).resolve().parent))
import artifacts,autoroute
from boardkit import via_rules as v

MM=lambda x:int(round(x*1e6))


def board(via_at,locked=False):
    """One 1.0 x 1.4 mm pad at 50,50 with 0.25 mm corners, and a via on its net."""
    b=p.BOARD();net=p.NETINFO_ITEM(b,'GND');b.Add(net)
    f=p.FOOTPRINT(b);f.SetReference('C1');b.Add(f)
    a=p.PAD(f);a.SetNumber('1');a.SetAttribute(p.PAD_ATTRIB_SMD);layers=p.LSET();layers.AddLayer(p.F_Cu);a.SetLayerSet(layers)
    a.SetShape(p.PAD_SHAPE_ROUNDRECT);a.SetSize(p.VECTOR2I(MM(1),MM(1.4)));a.SetRoundRectRadiusRatio(.25);a.SetPosition(p.VECTOR2I(MM(50),MM(50)));a.SetNet(net);f.Add(a)
    t=p.PCB_VIA(b);t.SetWidth(MM(.6));t.SetDrill(MM(.3));t.SetPosition(p.VECTOR2I(MM(via_at[0]),MM(via_at[1])));t.SetNet(net);t.SetLocked(locked);b.Add(t)
    e=p.PCB_SHAPE(b);e.SetShape(p.SHAPE_T_RECT);e.SetStart(p.VECTOR2I(MM(40),MM(40)));e.SetEnd(p.VECTOR2I(MM(60),MM(60)));e.SetLayer(p.Edge_Cuts);b.Add(e)
    return b


def at_corner(gap,degrees):
    r=.25;d=r+.15+gap;t=math.radians(degrees)
    return 50+.5-r+d*math.cos(t),50+.7-r+d*math.sin(t)


class Measurement(unittest.TestCase):
    def test_rounded_corner_is_never_overestimated(self):
        for gap in (.1490,.1495,.1499,.1512,.1600):
            for degrees in range(0,91,3):
                with self.subTest(gap=gap,degrees=degrees):
                    r=v.measure(board(at_corner(gap,degrees)));seen=r['tightest_hole_to_smd_pad_mm']
                    self.assertLessEqual(seen,gap+2e-6);self.assertGreater(seen,gap-.0012)
                    self.assertEqual(r['vias_in_smd_pads'],int(gap<.15))

    def test_same_net_and_locked_vias_are_reported(self):
        for locked in (False,True):
            for at in ((50,50),(51,50.2),at_corner(.10,45)): # on the pad, clear of it, then too close to a corner
                r=v.measure(board(at,locked));self.assertEqual(r['vias_in_smd_pads'],int(at!=(51,50.2)),(at,r))
        self.assertEqual(v.measure(board((50.75,50),True))['vias_in_smd_pads'],1) # copper overlaps, hole does not


class Module(unittest.TestCase):
    """Export must refuse before it plots anything."""
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name)/'modules/m'
        for d in ('electronics','validation'):(self.root/d).mkdir(parents=True)
        self.write(at_corner(.2,45));self.calls=[]
        self.saved=artifacts.ROOT,artifacts.run;artifacts.ROOT=Path(self.tmp.name);artifacts.run=lambda *a:self.calls.append(a)
    def tearDown(self):
        artifacts.ROOT,artifacts.run=self.saved;self.tmp.cleanup()
    def write(self,at,locked=False):
        self.file=self.root/'electronics/m.kicad_pcb';b=board(at,locked);p.SaveBoard(str(self.file),b);v.write_rule(self.root/'electronics','m')
        self.report={'board_sha256':hashlib.sha256(self.file.read_bytes()).hexdigest(),'solder_pad_vias':v.measure(b)};self.save()
    def save(self):(self.root/'validation/layout-checks.json').write_text(json.dumps(self.report))
    def refuses(self,words):
        with self.assertRaisesRegex(AssertionError,words):v.require_clear(self.root,'m')
        for export in (artifacts.export,artifacts.export_electronics):
            with self.assertRaisesRegex(AssertionError,words):export('m')
        self.assertEqual(self.calls,[])

    def test_good_board_is_accepted(self):v.require_clear(self.root,'m')
    def test_missing_measurement(self):
        (self.root/'validation/layout-checks.json').unlink();self.refuses('not measured')
    def test_report_without_via_measurement(self):
        del self.report['solder_pad_vias'];self.save();self.refuses('not measured')
    def test_report_from_older_method(self):
        del self.report['solder_pad_vias']['pad_polygon_error_mode'];self.save();self.refuses('not measured')
    def test_report_from_a_looser_method(self):
        good=dict(self.report['solder_pad_vias'])
        for key,value in (('comparison_tolerance_mm',.01),('pad_polygon_max_error_mm',.02),('pad_polygon_error_mode','ERROR_INSIDE'),('minimum_required_hole_to_pad_mm',.1)):
            with self.subTest(key=key):
                self.report['solder_pad_vias']={**good,key:value};self.save();self.refuses('not measured')
                self.report['solder_pad_vias']={k:q for k,q in good.items() if k!=key};self.save();self.refuses('not measured')
    def test_minimum_contradicts_a_clean_summary(self):
        good=dict(self.report['solder_pad_vias'])
        for value in (.14,.1499,0,-.15,float('nan'),float('inf'),float('-inf'),'0.2',True):
            with self.subTest(value=value):
                self.report['solder_pad_vias']={**good,'tightest_hole_to_smd_pad_mm':value};self.save();self.refuses('minimum via gap')
        self.report['solder_pad_vias']={**good,'tightest_hole_to_smd_pad_mm':None};self.save();self.refuses('no minimum')
        self.report['solder_pad_vias']={k:q for k,q in good.items() if k!='tightest_hole_to_smd_pad_mm'};self.save();self.refuses('no minimum')
        self.report['solder_pad_vias']={**good,'tightest_hole_to_smd_pad_mm':v.MIN_HOLE_TO_PAD_MM};self.save();v.require_clear(self.root,'m')
    def test_offender_list_must_be_present_and_empty(self):
        good=dict(self.report['solder_pad_vias'])
        for value in (None,[{'pad':'C1.1'}]):
            self.report['solder_pad_vias']={**good,'offenders':value};self.save();self.refuses('vias in solder pads')
    def test_distant_via_still_reports_a_minimum(self):
        self.write((57,57));self.assertGreater(self.report['solder_pad_vias']['tightest_hole_to_smd_pad_mm'],5);v.require_clear(self.root,'m')
    def test_stale_measurement(self):
        self.file.write_text(self.file.read_text()+'\n');self.refuses('stale')
    def test_failing_measurement(self):self.write((50,50));self.refuses('vias in solder pads')
    def test_missing_rule(self):
        v.rule_file(self.root/'electronics','m').unlink();self.refuses('missing or altered')
        with self.assertRaisesRegex(AssertionError,'missing or altered'):artifacts.check('m')
    def test_weakened_rule(self):
        f=v.rule_file(self.root/'electronics','m');f.write_text(f.read_text().replace('0.15mm','0.05mm'));self.refuses('missing or altered')

    def test_native_drc_reports_same_net_and_locked_vias(self):
        for at,locked,bad in ((at_corner(.2,45),False,False),((50.75,50),False,True),((50,50),True,True)):
            self.write(at,locked);out=self.root/'drc.json'
            subprocess.run([artifacts.CLI,'pcb','drc','--format','json','-o',str(out),str(self.file)],check=True,capture_output=True)
            hits=[q for q in json.loads(out.read_text())['violations'] if v.RULE in q['description']]
            self.assertEqual(bool(hits),bad,(at,locked,hits))


class EntryPoints(unittest.TestCase):
    def test_router_wrapper_refuses_vias_in_pads(self):
        for option in ('--router.autorouter.via_in_pad=true','--router.autorouter.via_touching_pad=true'):
            with self.assertRaises(AssertionError):autoroute.main('no.jar','no.dsn',str(Path(tempfile.gettempdir())/'never.ses'),option)
    def test_bongo_exporter_uses_the_same_gate(self):
        script=Path(__file__).resolve().parents[1]/'modules/bongo-fury/scripts/export_artifacts.py';space=runpy.run_path(str(script));seen=[]
        class Stop(Exception):pass
        def gate(root,slug):seen.append(slug);raise Stop
        shared=space['export'].__globals__;original=shared['require_clear']
        shared['require_clear']=gate
        try:
            with self.assertRaises(Stop):space['main']()
        finally:shared['require_clear']=original
        self.assertEqual(seen,['bongo-fury'])


if __name__=='__main__':unittest.main()
