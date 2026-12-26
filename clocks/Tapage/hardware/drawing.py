"""Small deterministic KiCad writer. Diagram coordinates are 50 mil grid steps."""
import collections, csv, json, uuid, re
from parts import root, parts, stock
q = lambda x:json.dumps(str(x),ensure_ascii=False)
# Keep schematic and PCB object links stable across the change of name.
uid = lambda s:q(uuid.uuid5(uuid.NAMESPACE_URL,'modul.arcore/mesure/M1/'+s))
mm = lambda v:round(v*1.27,5)
xy = lambda x,y:f'{mm(x)} {mm(y)}'
def font(size=1,align=''):
    return f'(effects(font(size {size} {size}))'+(f'(justify {align})' if align else '')+')'
def prop(name,value,x,y,hide=False):
    return f'(property {q(name)} {q(value)} (at {xy(x,y)} 0)'+('(hide yes)' if hide else '')+font(1.05)+')'
def poly(*coords):
    points=''.join(f'(xy {xy(*pt)})' for pt in coords)
    return f'(polyline(pts {points})(stroke(width 0.254)(type default))(fill(type none)))'
def box(w,h):
    return f'(rectangle(start {xy(3,2)})(end {xy(w-3,-h-2)})(stroke(width 0.254)(type default))(fill(type background)))'
def circ(x,y,r):
    return f'(circle(center {xy(x,y)})(radius {mm(r)})(stroke(width 0.254)(type default))(fill(type none)))'

manifest={}
libraries={}
class Page:
    def __init__(self,board,title,file=None):
        self.board=board
        self.file=file or board
        self.title=title
        self.id=uid(self.file)
        self.items=[]
        self.libs=set()
        self.pending={}
        self.path='/'+json.loads(uid(board))+('/'+json.loads(uid('link'+self.file)) if file else '')
        self.text(12,12,'TAPAGE   /   '+title,2.4)
        self.rule(12,17,317,17)
    def unique(self):
        return uid(self.file+'/'+str(len(self.items)))
    def text(self,x,y,label,size=1.28):
        self.items.append(f'(text {q(label)} (at {xy(x,y)} 0){font(size,"left")}(uuid {self.unique()}))')
    def rule(self,x,y,a,b):
        self.items.append(f'(polyline(pts(xy {xy(x,y)})(xy {xy(a,b)}))(stroke(width .2)(type default))(uuid {self.unique()}))')
    def wire(self,a,b):
        if a!=b:self.items.append(f'(wire(pts(xy {xy(*a)})(xy {xy(*b)}))(stroke(width 0)(type default))(uuid {self.unique()}))')
    def label(self,net,x,y,d=1):
        self.items.append(f'(global_label {q(net)}(shape bidirectional)(at {xy(x,y)} {0 if d>0 else 180}){font(.94,"left" if d>0 else "right")}(uuid {self.unique()}))')
    def join(self,*keys,via=(),tap=None):
        """Join terminals with visible wire instead of labels."""
        a,b=[self.pending.pop(k) for k in keys]
        assert a[3]==b[3],(a,b)
        assert via or a[1]==b[1] or a[0]==b[0],(a,b)
        path=[a[:2],*via,b[:2]]
        if tap is not None:
            # Give an inline global label its own branch clear of the wire.
            x,y=tap,a[1]
            assert not via and a[0]<x<b[0]
            path.insert(1,(x,y))
            self.wire((x,y),(x,y-3))
            self.label(a[3],x,y-3)
            self.items.append(f'(junction(at {xy(x,y)})(diameter 0)(color 0 0 0 0)(uuid {self.unique()}))')
        for x,y in zip(path,path[1:]):self.wire(x,y)
    def place(self,ref,key,x,y,name,graphics,pins,rx,ry,value=None,offset=False):
        data=parts[key]
        value=value or data['value']
        prefix=ref.rstrip('0123456789')
        name='M_'+name
        # A local library copy plus the embedded symbol keep a checkout portable.
        lib=f'(symbol "{name}"(pin_names(offset 1.0)'+('(hide yes)' if offset else '')+')'
        if offset:lib+='(pin_numbers(hide yes))'
        lib+='(exclude_from_sim no)(in_bom yes)(on_board yes)'+prop('Reference',prefix,rx,-ry)+prop('Value',name,rx,-ry-1.6)
        lib+=f'(symbol "{name}_0_1" {graphics})(symbol "{name}_1_1"'
        conns={}
        for num,pn,typ,dx,dy,d,net in pins:
            num=str(num)
            conns[num]=net
            lib+=f'(pin {typ} line(at {xy(dx,-dy)} {0 if d<0 else 180})(length {mm(1 if offset else 3)})(name {q(pn)} {font(.94)})(number {q(num)} {font(.85)}))'
            if net is None:self.items.append(f'(no_connect(at {xy(x+dx,y+dy)})(uuid {self.unique()}))')
            else:self.pending[(ref,num)]=(x+dx,y+dy,d,net)
        lib+='))'
        assert libraries.setdefault(name,lib)==lib,name
        self.libs.add(name)
        assert ref not in manifest
        manifest[ref]=dict(board=self.board,page=self.file,key=key,pins=conns)
        fields=prop('Reference',ref,x+rx,y+ry)+prop('Value',value,x+rx,y+ry+1.6,key=='tp')
        for k,v in [('Footprint',data['footprint']),('Datasheet',data['url']),('MPN',data['mpn']),('JLCPCB',data['code'])]:
            fields+=prop(k,v,x,y,True)
        self.items.append(f'''(symbol(lib_id "Tapage:{name}")(at {xy(x,y)} 0)(unit 1)(in_bom yes)(on_board yes)(dnp no)
            (uuid {uid(ref)}){fields}(instances(project "{self.board}"(path "{self.path}"(reference "{ref}")(unit 1)))))''')
    def block(self,ref,key,x,y,left,right,w=25,step=3,value=None,name=None):
        # Each pin row contains a physical pad, a name, a net and an electrical role.
        pp=[]
        for d,rows in [(-1,left),(1,right)]:
            for i,row in enumerate(rows):
                if row is None:continue
                num,pn,net,*typ=row
                pp.append((num,pn,typ[0] if typ else 'passive',0 if d<0 else w,step*i,d,net))
        self.place(ref,key,x,y,name or key,box(w,(max(len(left),len(right))-1)*step),pp,w/2,-5.6,value)
    def inline(self,ref,key,x,y,a,b):
        # Anchor at body centre. Current flows from left toward the cathode.
        if key in ['D','led']:
            art=poly((-2,0),(-1.3,0),(-1.3,1.3),(1.3,0),(-1.3,-1.3),(-1.3,0))+poly((1.3,1.3),(1.3,-1.3))+poly((1.3,0),(2,0))
            if key=='led':
                for i in [0,1.15]:art+=poly((i-.7,1.25),(i+.1,2.05),(i-.37,2.05),(i+.1,2.05),(i+.1,1.57))
            else:art+=poly((.8,1),( .8,1.3),(1.3,1.3))+poly((1.3,-1.3),(1.8,-1.3),(1.8,-1))
            ids=('2','1'); shape=key
        elif ref[0]=='C':
            art=poly((-2,0),(-.45,0))+poly((-.45,-1.5),(-.45,1.5))+poly((.45,-1.5),(.45,1.5))+poly((.45,0),(2,0))
            ids=('1','2');shape='C'
        else:
            art=poly((-2,-.8),(-2,.8),(2,.8),(2,-.8),(-2,-.8))
            ids=('1','2');shape='R'
        self.place(ref,key,x,y,shape,art,[(ids[0],'~','passive',-3,0,-1,a),(ids[1],'~','passive',3,0,1,b)],0,-4.7 if key=='led' else -3.9,offset=True)
        return (ref,ids[0]),(ref,ids[1])
    def tp(self,ref,x,y,net):
        self.place(ref,'tp',x,y,'TP',circ(1.75,0,.75),[(1,'~','passive',0,0,-1,net)],1.75,-2.3,offset=True)
    def finish(self,children):
        for x,y,d,net in self.pending.values():
            self.wire((x,y),(x+d*3,y))
            self.label(net,x+d*3,y,d)
        for i,page in enumerate(children):
            link=uid('link'+page.file)
            x=16+i*90
            self.items.append(f'''(sheet(at {xy(x,209)})(size {xy(75,9)})(stroke(width .254)(type default))(fill(color 0 0 0 0))
            (uuid {link})(property "Sheetname" "{page.title}"(at {xy(x,208)} 0){font(1.2,'left bottom')})
            (property "Sheetfile" "{page.file}.kicad_sch"(at {xy(x,219)} 0){font(1,'left top')})
            (instances(project "{self.board}"(path "{self.path}"(page "{i+2}")))))''')
        libs='\n'.join(libraries[k].replace(f'(symbol "{k}"',f'(symbol "Tapage:{k}"',1) for k in sorted(self.libs))
        entry='(sheet_instances(path "/"(page "1")))' if self.file==self.board else ''
        items='\n'.join(self.items)
        s=f'''(kicad_sch(version 20250114)(generator "tapage")(uuid {self.id})(paper "A3")
        (title_block(title "{self.title}")(rev "M2.0")(company "MODUL.ARCORE    /    TAPAGE    /    {self.board}")
        (comment 1 "10 HP     /     SCHEMATIC PROTOTYPE     /     NOT FOR FABRICATION"))
        (lib_symbols {libs})
        {items}
        {entry}(embedded_fonts no))'''
        (root/self.board/(self.file+'.kicad_sch')).write_text(s+'\n')

def save(pages):
    board=pages[0].board
    for i,p in enumerate(pages): p.finish(pages[1:] if i==0 else [])
    directory=root/board
    for kind,ext in [('sym','kicad_sym'),('fp','pretty')]:
        (directory/(kind+'-lib-table')).write_text('('+kind+'_lib_table (version 7)\n(lib (name "Tapage")(type "KiCad")(uri "${KIPRJMOD}/../Tapage.'+ext+'")(options "")(descr "Tapage M2")))\n')
    pro=directory/(board+'.kicad_pro')
    prior=json.loads(pro.read_text()) if pro.exists() else {}
    pro.write_text(json.dumps({**prior,'meta':{'filename':board+'.kicad_pro','version':1},'sheets':[[json.loads(p.id if i==0 else uid('link'+p.file)),p.title] for i,p in enumerate(pages)]},indent=2)+'\n')

def exports():
    (root/'Tapage.kicad_sym').write_text('(kicad_symbol_lib(version 20241209)(generator "tapage")\n'+'\n'.join(libraries.values())+')\n')
    (root/'checks'/'expected.json').write_text(json.dumps(manifest,indent=2)+'\n')
    lines=collections.defaultdict(list)
    for r,p in manifest.items():
        if p['key']!='tp':lines[p['board'],p['key']].append(r)
    lines['Face','glass']=['LCD1'];lines['Face','knob']=['CAP1']
    with (root/'BOM.csv').open('w',newline='') as f:
        out=csv.writer(f,lineterminator='\n')
        out.writerow(['Board','Qty','Designators','Value','Maker','MPN','Footprint','Assembly','JLCPCB','Library','Can presell','Overseas stock','Initial price (raw)','Notes','Source'])
        for (board,key),refs in sorted(lines.items()):
            d=parts[key];code=d['code'];j=stock.get(code,{})
            out.writerow([board,len(refs),' '.join(refs),d['value'],d['maker'],d['mpn'],d['footprint'],'JLC' if code else 'Wave' if key=='enc' else 'Hand',code,
                {'base':'Basic','expand':'Extended'}.get(j.get('componentLibraryType'),''),j.get('canPresaleNumber',''),j.get('overseasStockCount',''),j.get('initialPrice',''),d['spec'],d['url']])
