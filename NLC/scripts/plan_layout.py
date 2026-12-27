"""Pin-aware placement proposals from native geometry; run with the project venv.

Produces explicit placements and local supply/ground routes for native DRC and
manual review. It does not declare electrical performance from geometric scores.
"""
from pathlib import Path
import json
import math
import sys
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
RAILS = {'GND', '+12V', '-12V', '+5V'}


def shifted(bb, x, y, margin=0):
    return [bb[0]+x-margin, bb[1]+y-margin, bb[2]+x+margin, bb[3]+y+margin]


def overlap(a, b):
    return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]


def segment_hits(a, b, rect):
    # Liang-Barsky clipping, inclusive at the requested clearance boundary.
    low, high = 0., 1.
    for k in (0, 1):
        delta = b[k] - a[k]
        if abs(delta) < 1e-10:
            if a[k] < rect[k] or a[k] > rect[k+2]:
                return False
        else:
            t, u = (rect[k]-a[k])/delta, (rect[k+2]-a[k])/delta
            low, high = max(low, min(t, u)), min(high, max(t, u))
            if low > high:
                return False
    return True


class Planner:
    def __init__(self, slug):
        self.slug = slug
        self.d = json.loads((ROOT/'tmp/layout-revision'/(slug+'-geometry.json')).read_text())
        self.parts = self.d['parts']; self.placed = {}; self.occupied = []; self.front = []
        self.seed = []; self.bypasses = []; self.vias = []
        x,y,w,h = self.d['bounds']; self.bounds = [x+.5,y+.5,x+w-.5,y+h-.5]
        self.grid = [(round(xx,3),round(yy,3)) for xx in np.arange(x+.75,x+w-.5,.5)
                     for yy in np.arange(y+.75,y+h-.5,.5)]
        self.net_weights = {}
        self.critical_nets = []
        if slug == 'triple-sloth':
            self.critical_nets = [f'{prefix}_SUM{i}' for prefix in 'IAT' for i in (1,2,3)]
        if slug == 'choral-generator':
            self.critical_nets = [f'CH{i}_{suffix}' for i in range(1,4)
                for suffix in ('TIMEC','TANK','CLK1','CLK2','C1A','C1B','C2A','C2B','C2C')]
        if slug=='beat-freqs':self.critical_nets=['DELAY1','DELAY2','COUNT1','COUNT2']
        if slug=='divide-and-conquer':self.critical_nets=['CLK3_XOR','CLK5_XOR_A','CLK5_XOR_C','CLK7_XOR']
        if slug=='bindubba':self.critical_nets=['CV_SUM','CV_REINV','SLEW1_CAP','SLEW2_CAP','X_CLOCK_LOGIC','Y_CLOCK_LOGIC']
        self.net_weights = {n:12 for n in self.critical_nets}
        if slug == 'choral-generator':
            for i in range(1,4):
                for suffix in ('C1A','C1B','C2A','C2B','C2C'):
                    self.net_weights[f'CH{i}_{suffix}']=80
        for ref in self.d['controls']:
            self.placed[ref] = self.original(ref)
            x,y,a = self.placed[ref]; geom = self.geom(ref,a)
            self.front.append(shifted(geom['court'],x,y))
            self.occupied += [shifted(p['bbox'],x,y,.28) for p in geom['pads']]
        self.add('J1',self.original('J1'))

    def original(self, ref):
        x,y,a = self.parts[ref]['original']
        return [round(x,4),round(y,4),round(a)%360]

    def geom(self, ref, a):
        return self.parts[ref]['angles'][str(int(a)%360)]

    def pads(self, ref, loc):
        x,y,a = loc
        return [{**p,'ref':ref,'x':p['x']+x,'y':p['y']+y,
                 'bbox':shifted(p['bbox'],x,y)} for p in self.geom(ref,a)['pads']]

    def allpads(self, extra=None):
        return [p for r,loc in {**self.placed,**(extra or {})}.items() for p in self.pads(r,loc)]

    def fits(self, ref, loc, occupied=None):
        x,y,a = loc; geom = self.geom(ref,a)
        bb = shifted(geom['court'],x,y,.16)
        if bb[0]<self.bounds[0] or bb[1]<self.bounds[1] or bb[2]>self.bounds[2] or bb[3]>self.bounds[3]:
            return False
        if any(overlap(bb,o) for o in (self.occupied if occupied is None else occupied)):
            return False
        if self.slug=='choral-generator' and ref.startswith('RV') and not self.parts[ref]['front']:
            # Keep tall rear trimmers out of the shrouded header's cable exit
            # and with their own channel. Low SMT parts may sit below the ribbon.
            if overlap(bb,[37.5,19.5,53.5,39.5]):return False
            channel=int(ref[2:])//100
            if not (16+20*(channel-1)<=loc[1]<=39+20*(channel-1)):return False
        for pad in geom['pads']:
            if pad['through'] and any(overlap(shifted(pad['bbox'],x,y,.15),b) for b in self.front):
                return False
        return True

    def add(self, ref, loc):
        self.placed[ref] = list(loc)
        self.occupied.append(shifted(self.geom(ref,loc[2])['court'],loc[0],loc[1],.16))

    def clear_line(self, a, b, net, pads, width=.25):
        return not any(p['net'] != net and segment_hits(a,b,shifted(p['bbox'],0,0,.205+width/2)) for p in pads)

    def ground_via(self, pad, allpads):
        a = (pad['x'],pad['y']); choices = []
        for length in (1.1,1.25,1.4,1.55,1.75,2.0):
            for dx,dy in ((1,0),(-1,0),(0,1),(0,-1)):
                b = (a[0]+dx*length,a[1]+dy*length)
                if any(math.hypot(b[0]-v['at'][0],b[1]-v['at'][1])<.7 for v in self.vias):continue
                if not (self.bounds[0]+.1<b[0]<self.bounds[2]-.1 and self.bounds[1]+.1<b[1]<self.bounds[3]-.1):continue
                # Keep via copper (>=0.30 mm radius + 0.10 mm clearance = 0.40 mm) off ALL SMD pads,
                # including same-net GND pads, so Freerouting never enables via_in_pad.
                if any(overlap([b[0]-(.51 if p['net']!='GND' or p['through'] else .40),
                                b[1]-(.51 if p['net']!='GND' or p['through'] else .40),
                                b[0]+(.51 if p['net']!='GND' or p['through'] else .40),
                                b[1]+(.51 if p['net']!='GND' or p['through'] else .40)],p['bbox']) for p in allpads):continue
                if not self.clear_line(a,b,'GND',allpads):continue
                choices.append((length,b))
        return min(choices)[1] if choices else None

    def cap_bundle(self, ic, loc, caprefs):
        placed = {ic:loc}; occupied = self.occupied+[shifted(self.geom(ic,loc[2])['court'],loc[0],loc[1],.13)]
        routes, caps, vias = [],[],[]
        for cap in sorted(caprefs,key=lambda r:(not self.parts[r]['value'].startswith('100n'),r)):
            cp0 = self.geom(cap,0)['pads']
            rail = next(p['net'] for p in cp0 if p['net'] in RAILS-{'GND'})
            supply_pin=self.d.get('supply_pins',{}).get(ic,{}).get(rail)
            pin = next(p for p in self.pads(ic,loc) if p['net']==rail and (supply_pin is None or p['pin']==supply_pin))
            a = (pin['x'],pin['y']); best = None
            pads = self.allpads(placed)
            max_distance = 3.2 if self.parts[cap]['value'].startswith('100n') else 5.0
            for angle in (0,90,180,270):
                cg = self.geom(cap,angle)
                supply = next(p for p in cg['pads'] if p['net']==rail)
                ground = next(p for p in cg['pads'] if p['net']=='GND')
                for dx in np.arange(-max_distance,max_distance+.01,.25):
                    for dy in np.arange(-max_distance,max_distance+.01,.25):
                        gap = math.hypot(dx,dy)
                        if gap<1.5 or gap>max_distance:continue
                        if best and gap>=best[0]-.00001:continue
                        target=(a[0]+dx,a[1]+dy)
                        q=[round(target[0]-supply['x'],4),round(target[1]-supply['y'],4),angle]
                        if not self.fits(cap,q,occupied):continue
                        actual_pads=self.pads(cap,q)
                        if not self.clear_line(a,target,rail,pads+actual_pads):continue
                        gp=next(p for p in actual_pads if p['net']=='GND')
                        via=self.ground_via(gp,pads+actual_pads)
                        if via is None:continue
                        best=(gap,q,target,gp,via)
            if best is None:return None
            gap,q,target,gp,via=best
            placed[cap]=q;occupied.append(shifted(self.geom(cap,q[2])['court'],q[0],q[1],.13))
            occupied.append([via[0]-.35,via[1]-.35,via[0]+.35,via[1]+.35])
            routes += [{'net':rail,'points':[a,target],'width':.30,'layer':'B.Cu','purpose':cap+' supply'},
                       {'net':'GND','points':[(gp['x'],gp['y']),via],'width':.30,'layer':'B.Cu','purpose':cap+' return'}]
            vias.append({'net':'GND','at':via,'purpose':cap+' return'})
            caps.append({'ic':ic,'pin':pin['pin'],'rail':rail,'capacitor':cap,
                         'supply_pad_distance_mm':round(gap,4),'return_via_mm':[round(t,4) for t in via]})
        return placed,occupied,routes,caps,vias

    def place_ic(self, ref):
        original=self.original(ref); target=original[:2]
        if self.slug=='bindubba' and ref=='U4':
            pad=next(p for p in self.pads('U12',self.placed['U12']) if p['pin']=='13')
            target=[pad['x'],pad['y']]
        if self.slug=='bindubba' and ref in ('U5','U6'):
            # Put the two slew capacitor inputs beside the open corridor at
            # the matrix edge, where the vactrol through-hole leads fit.
            # The far-right control strip is too crowded for those leads.
            target=[84,44 if ref=='U5' else 55]
        if self.slug=='divide-and-conquer' and ref=='U9':
            loads=[next(p for p in self.pads(r,self.placed[r]) if p['pin']==pin)
                   for r,pin in [('U5','3'),('U6','3'),('U7','3'),('U7','11')]]
            target=[sum(p[k] for p in loads)/len(loads) for k in ('x','y')]
        if self.slug=='choral-generator' and ref=='U90':
            target=[45.5,48.0]
        if self.slug=='choral-generator' and ref in ('U14','U24','U34'):
            bbd='U'+str(int(ref[1:])+1)
            pads=[p for p in self.pads(bbd,self.placed[bbd]) if p['pin'] in ('2','6')]
            target=[sum(p[k] for p in pads)/2 for k in ('x','y')]
        caps=[r for r,u in self.d['near'].items() if u==ref]
        candidates=[]
        for angle in (original[2],(original[2]+90)%360,(original[2]+180)%360,(original[2]+270)%360):
            g=self.geom(ref,angle); centre=[(g['court'][k]+g['court'][k+2])/2 for k in (0,1)]
            for x,y in self.grid:
                cost=math.hypot(x-target[0],y-target[1])+.8*(angle!=original[2])
                if self.slug=='choral-generator' and ref in ('U14','U24','U34'):
                    cost=math.hypot(x+centre[0]-target[0],y+centre[1]-target[1])+.5*(angle!=original[2])
                candidates.append((cost,[x,y,angle]))
        candidates.append((-.01,original)) if target==original[:2] else None
        for cost,loc in sorted(candidates):
            if not self.fits(ref,loc):continue
            bundle=self.cap_bundle(ref,loc,caps)
            if bundle is None:continue
            placed,occupied,routes,records,vias=bundle
            self.placed.update(placed);self.occupied=occupied;self.seed+=routes;self.bypasses+=records;self.vias+=vias
            print(self.slug,ref,'at',loc,'bypass mm',[r['supply_pad_distance_mm'] for r in records],flush=True)
            return
        raise RuntimeError('No IC+bypass placement for '+ref)

    def place_part(self, ref, critical=False):
        original=self.original(ref)
        if not critical and self.fits(ref,original):
            self.add(ref,original);return
        allpads=self.allpads(); anchors={}
        for pad in self.geom(ref,0)['pads']:
            if not pad['net'] or pad['net'] in RAILS:continue
            points=[(q['x'],q['y']) for q in allpads if q['net']==pad['net']]
            if points:anchors[pad['pin']]=(pad['net'],points)
        candidates=[]
        for angle in (0,90,180,270):
            g=self.geom(ref,angle)
            for x,y in self.grid:
                cost=.15*math.hypot(x-original[0],y-original[1])
                if not anchors:cost+=math.hypot(x-original[0],y-original[1])
                for pad in g['pads']:
                    if pad['pin'] not in anchors:continue
                    net,points=anchors[pad['pin']]
                    cost+=self.net_weights.get(net,1)*min(math.hypot(x+pad['x']-xx,y+pad['y']-yy) for xx,yy in points)
                candidates.append((cost,[x,y,angle]))
        for cost,loc in sorted(candidates):
            if self.fits(ref,loc):self.add(ref,loc);return
        raise RuntimeError('No placement for '+ref)

    def run(self):
        ics=[r for r in self.parts if r.startswith('U')]
        def rank(r):
            g=self.geom(r,0);b=g['court'];area=(b[2]-b[0])*(b[3]-b[1])
            if self.slug=='choral-generator':
                if r in ('U15','U25','U35'):return (0,r)
                if r in ('U14','U24','U34'):return (1,r)
            return (2,-area,r)
        for ref in sorted(ics,key=rank):self.place_ic(ref)
        critical=[]
        if self.slug=='choral-generator':
            for i in (1,2,3):
                n=i*100
                critical += [f'Q{n+4}',f'R{n+12}',f'C{n+1}']+[f'R{n+k}' for k in range(50,55)]
        elif self.slug=='triple-sloth':
            critical=[r for r in self.parts if r not in self.placed and any(p['net'] in self.critical_nets for p in self.geom(r,0)['pads'])]
            critical.sort(key=lambda r:(not r.startswith('C'),r))
        elif self.slug=='beat-freqs':critical=['C1','C2','R21','R22']
        elif self.slug=='bindubba':critical=['OC1','OC2','C1','C2','R90','R91','R92']
        for ref in critical:self.place_part(ref,True)
        remaining=[r for r in self.parts if r not in self.placed]
        def part_rank(r):
            g=self.geom(r,0);b=g['court'];area=(b[2]-b[0])*(b[3]-b[1])
            return (-area,r)
        for ref in sorted(remaining,key=part_rank):self.place_part(ref)
        # Local ground stitching at the CMOS and BBD ground pins supplements
        # each capacitor's return via; op-amp signal-ground pins are not returns.
        if self.slug=='choral-generator':
            for ref in ('U14','U24','U34','U15','U25','U35','U90'):
                pin='7' if ref.endswith('4') else '2' if ref=='U90' else '1'
                pad=next(p for p in self.pads(ref,self.placed[ref]) if p['pin']==pin)
                via=self.ground_via(pad,self.allpads())
                if via:
                    self.seed.append({'net':'GND','points':[(pad['x'],pad['y']),via],'width':.30,'layer':'B.Cu','purpose':ref+' ground'})
                    self.vias.append({'net':'GND','at':via,'purpose':ref+' ground'})
            # Second thermal ground via on opposite side of U90 (pins 6/7).
            pad=next(p for p in self.pads('U90',self.placed['U90']) if p['pin']=='6')
            via=self.ground_via(pad,self.allpads())
            if via:
                self.seed.append({'net':'GND','points':[(pad['x'],pad['y']),via],'width':.30,'layer':'B.Cu','purpose':'U90 thermal ground'})
                self.vias.append({'net':'GND','at':via,'purpose':'U90 thermal ground'})
        for ref,pin in self.d.get('ground_pins',{}).items():
            pad=next(p for p in self.pads(ref,self.placed[ref]) if p['pin']==pin)
            via=self.ground_via(pad,self.allpads())
            if via is None:raise RuntimeError('No local logic ground via for '+ref)
            self.seed.append({'net':'GND','points':[(pad['x'],pad['y']),via],'width':.30,'layer':'B.Cu','purpose':ref+' ground'})
            self.vias.append({'net':'GND','at':via,'purpose':ref+' ground'})
        # Add distributed ground-plane stitching vias on the first-seven boards so
        # F.Cu and B.Cu ground pours are stitched across the full board height.
        if self.slug in ('hypster','triple-sloth','bongo-fury','lets-splosh','choral-generator','razors','valmorification'):
            allp=self.allpads()
            bx,by,bw,bh=self.d['bounds']
            nx=2 if bw<25 else 3 if bw<50 else 4
            ny=5 if bw<25 else 6
            for ix in range(nx):
                for iy in range(ny):
                    tx=bx+2.2+(bw-4.4)*(ix/(max(1,nx-1)))
                    ty=by+8.0+(bh-16.0)*(iy/(max(1,ny-1)))
                    best=None
                    for dx in np.arange(-3.0,3.01,1.0):
                        for dy in np.arange(-3.0,3.01,1.0):
                            vx,vy=round(tx+dx,3),round(ty+dy,3)
                            if not (bx+1.2<vx<bx+bw-1.2 and by+1.2<vy<by+bh-1.2):continue
                            if any(math.hypot(vx-v['at'][0],vy-v['at'][1])<4.0 for v in self.vias):continue
                            if any(overlap([vx-.85,vy-.85,vx+.85,vy+.85],p['bbox']) for p in allp):continue
                            if any(overlap([vx-.55,vy-.55,vx+.55,vy+.55],o) for o in self.occupied):continue
                            d=math.hypot(dx,dy)
                            if best is None or d<best[0]:best=(d,[vx,vy])
                    if best:
                        self.vias.append({'net':'GND','at':best[1],'purpose':f'stitch_{ix}_{iy}'})
        result={'revision':'A0 layout correction','positions':self.placed,'local_routes':self.seed,
                'ground_vias':self.vias,'bypass_connections':self.bypasses,'critical_nets':self.critical_nets,
                'geometry_only':True,'native_drc_required':True,
                'native_design_rules':json.loads((ROOT/'modules'/self.slug/'electronics'/(self.slug+'.kicad_pro')).read_text())['board']['design_settings']['rules']}
        out=ROOT/'modules'/self.slug/'layout-constraints.json';out.write_text(json.dumps(result,indent=2)+'\n')
        print(self.slug,'saved placement; moved',sum(self.original(r)!=loc for r,loc in self.placed.items()),'parts',flush=True)


if __name__=='__main__':
    for slug in sys.argv[1:]:Planner(slug).run()
