"""Route short sensitive connections before the general autorouter.

Uses native pad geometry and explicit reviewed placements. The resulting tracks
are fixed in DSN and must pass native KiCad DRC; this is not an electrical model.
Run with the project venv.
"""
from pathlib import Path
import heapq
import json
import math
import sys
import numpy as np
from plan_layout import shifted

ROOT=Path(__file__).resolve().parents[1]
STEP=.2


class Router:
    def __init__(self,slug):
        self.slug=slug
        self.geo=json.loads((ROOT/'tmp/layout-revision'/(slug+'-geometry.json')).read_text())
        self.file=ROOT/'modules'/slug/'layout-constraints.json';self.spec=json.loads(self.file.read_text())
        project=json.loads((ROOT/'modules'/slug/'electronics'/(slug+'.kicad_pro')).read_text())
        self.width=max(.2,project['board']['design_settings']['rules']['min_track_width'])
        self.routes=list(self.spec['local_routes']);self.vias=list(self.spec['ground_vias'])
        self.pads=[]
        x,y,w,h=self.geo['bounds'];self.x0,self.y0=x+.5,y+.5
        self.nx=int((w-1)/STEP)+1;self.ny=int((h-1)/STEP)+1
        for ref,(x,y,a) in self.spec['positions'].items():
            part=self.geo['parts'][ref]
            for pad in part['angles'][str(a)]['pads']:
                self.pads.append({**pad,'ref':ref,'front':part['front'],
                                  'x':pad['x']+x,'y':pad['y']+y,'bbox':shifted(pad['bbox'],x,y)})

    def node(self,point,layer=1):
        return (round((point[0]-self.x0)/STEP),round((point[1]-self.y0)/STEP),layer)

    def point(self,node):
        return [round(self.x0+node[0]*STEP,4),round(self.y0+node[1]*STEP,4)]

    def rect(self,array,box,layers):
        x0=max(0,math.ceil((box[0]-self.x0)/STEP));x1=min(self.nx-1,math.floor((box[2]-self.x0)/STEP))
        y0=max(0,math.ceil((box[1]-self.y0)/STEP));y1=min(self.ny-1,math.floor((box[3]-self.y0)/STEP))
        for layer in layers:array[layer,x0:x1+1,y0:y1+1]=True

    def segment(self,array,a,b,radius,layers):
        box=[min(a[0],b[0])-radius,min(a[1],b[1])-radius,max(a[0],b[0])+radius,max(a[1],b[1])+radius]
        x0=max(0,math.ceil((box[0]-self.x0)/STEP));x1=min(self.nx-1,math.floor((box[2]-self.x0)/STEP))
        y0=max(0,math.ceil((box[1]-self.y0)/STEP));y1=min(self.ny-1,math.floor((box[3]-self.y0)/STEP))
        if x1<x0 or y1<y0:return
        xx=self.x0+np.arange(x0,x1+1)[:,None]*STEP;yy=self.y0+np.arange(y0,y1+1)[None,:]*STEP
        dx,dy=b[0]-a[0],b[1]-a[1];den=dx*dx+dy*dy
        t=np.clip(((xx-a[0])*dx+(yy-a[1])*dy)/den,0,1) if den else 0
        inside=(xx-a[0]-t*dx)**2+(yy-a[1]-t*dy)**2<=radius**2
        for layer in layers:array[layer,x0:x1+1,y0:y1+1]|=inside

    def masks(self,net):
        blocked=np.zeros((2,self.nx,self.ny),dtype=bool)
        via=np.zeros_like(blocked)
        for pad in self.pads:
            layers=[0,1] if pad['through'] else [0 if pad['front'] else 1]
            if pad['net']!=net:self.rect(blocked,shifted(pad['bbox'],0,0,.22+self.width/2),layers)
            # Keep vias out of all pads, including same-net solder lands.
            self.rect(via,shifted(pad['bbox'],0,0,.515),[0,1])
        for route in self.routes:
            if route['net']==net:continue
            layers=[1 if route['layer']=='B.Cu' else 0]
            for a,b in zip(route['points'],route['points'][1:]):
                self.segment(blocked,a,b,.215+(self.width+route['width'])/2,layers)
                self.segment(via,a,b,.515+route['width']/2,[0,1])
        for v in self.vias:
            if v['net']!=net:
                self.segment(blocked,v['at'],v['at'],.615,[0,1])
                self.segment(via,v['at'],v['at'],.815,[0,1])
        return blocked,via

    def path(self,start,tree,blocked,via,allow_vias):
        xs=[n[0] for n in tree];ys=[n[1] for n in tree]
        bounds=min(xs),min(ys),max(xs),max(ys)
        def h(q):
            dx=max(bounds[0]-q[0],0,q[0]-bounds[2]);dy=max(bounds[1]-q[1],0,q[1]-bounds[3])
            return max(dx,dy)+.41421356*min(dx,dy)
        costs={start:0.};parent={};queue=[(h(start),0.,start)]
        while queue:
            _,cost,node=heapq.heappop(queue)
            if cost!=costs.get(node):continue
            if node in tree:
                result=[node]
                while node in parent:node=parent[node];result.append(node)
                return list(reversed(result))
            x,y,l=node
            for dx,dy in ((1,0),(-1,0),(0,1),(0,-1),(1,1),(1,-1),(-1,1),(-1,-1)):
                xx,yy=x+dx,y+dy
                if not(0<=xx<self.nx and 0<=yy<self.ny) or blocked[l,xx,yy]:continue
                if dx and dy and (blocked[l,xx,y] or blocked[l,x,yy]):continue
                other=(xx,yy,l);new=cost+(1.41421356 if dx and dy else 1)*(1.02 if l==0 else 1)
                if new<costs.get(other,math.inf):costs[other]=new;parent[other]=node;heapq.heappush(queue,(new+h(other),new,other))
            if allow_vias and not via[0,x,y] and not blocked[1-l,x,y]:
                other=x,y,1-l;new=cost+30
                if new<costs.get(other,math.inf):costs[other]=new;parent[other]=node;heapq.heappush(queue,(new+h(other),new,other))
        return None

    def route(self,net):
        pads=[p for p in self.pads if p['net']==net]
        pads.sort(key=lambda p:(not p['ref'].startswith('U'),p['ref'],p['pin']))
        blocked,via=self.masks(net)
        nodes=[]
        for pad in pads:
            layer=0 if pad['front'] and not pad['through'] else 1
            node=self.node((pad['x'],pad['y']),layer)
            if blocked[layer,node[0],node[1]]:raise RuntimeError('Blocked escape at '+net+' '+pad['ref']+':'+pad['pin'])
            nodes.append(node)
        tree={nodes[0]};connected=[0];pending=list(range(1,len(nodes)));paths=[]
        allow_vias=('CLK' in net or '_CLOCK_LOGIC' in net or '_C1' in net or '_C2' in net)
        while pending:
            i=min(pending,key=lambda i:min(math.dist(nodes[i][:2],nodes[j][:2]) for j in connected))
            path=self.path(nodes[i],tree,blocked,via,False if net.endswith('_CLOCK_LOGIC') else allow_vias)
            if path is None and net.endswith('_CLOCK_LOGIC'):
                path=self.path(nodes[i],tree,blocked,via,True)
            if path is None:raise RuntimeError('No short route for '+net+' at '+pads[i]['ref'])
            paths.append(path);tree.update(path);connected.append(i);pending.remove(i)
        newroutes=[];newvias=[]
        for pad,node in zip(pads,nodes):
            a=[pad['x'],pad['y']];b=self.point(node)
            if math.dist(a,b)>.00001:newroutes.append({'net':net,'points':[a,b],'width':self.width,'layer':'B.Cu' if node[2] else 'F.Cu','purpose':'critical pad escape'})
        for path in paths:
            current=[path[0]]
            def save(nodes):
                if len(nodes)<2:return
                simple=[nodes[0]]
                for j in range(1,len(nodes)-1):
                    a,b,c=nodes[j-1],nodes[j],nodes[j+1]
                    if (b[0]-a[0],b[1]-a[1])!=(c[0]-b[0],c[1]-b[1]):simple.append(b)
                simple.append(nodes[-1]);newroutes.append({'net':net,'points':[self.point(n) for n in simple],
                    'width':self.width,'layer':'B.Cu' if nodes[0][2] else 'F.Cu','purpose':'sensitive net'})
            for previous,node in zip(path,path[1:]):
                if previous[2]!=node[2]:
                    save(current);newvias.append({'net':net,'at':self.point(node),'purpose':'critical transition'});current=[node]
                else:current.append(node)
            save(current)
        self.routes+=newroutes;self.vias+=newvias
        length=sum(math.dist(a,b) for r in newroutes for a,b in zip(r['points'],r['points'][1:]))
        print(self.slug,net,round(length,3),'mm',len(newvias),'vias',flush=True)

    def run(self):
        nets=self.spec['critical_nets']
        if self.slug=='choral-generator':
            # Keep each driver's short series-resistor connection first;
            # route the shared clock branches around those local connections.
            nets=sorted(nets,key=lambda n:('CLK' in n,n))
        for net in nets:self.route(net)
        self.spec['critical_routes']=self.routes[len(self.spec['local_routes']):]
        self.spec['critical_vias']=self.vias[len(self.spec['ground_vias']):]
        self.file.write_text(json.dumps(self.spec,indent=2)+'\n')


if __name__=='__main__':
    for slug in sys.argv[1:]:Router(slug).run()
