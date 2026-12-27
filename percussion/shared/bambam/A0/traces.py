"""Draw the nominal ngspice results exported by verify.py, using volts throughout."""
from pathlib import Path
from html import escape

def draw(temp,out):
    def load(name):
        return [list(map(float,r.split())) for r in (temp/(name+'.txt')).read_text().splitlines()]
    strike,folder,stereo,mono=map(load,['Strike','Folder','Stereo','FoldDown'])
    ink,dim,mint,gold,orange='#eff4ef','#9cbbb8','#73e4c4','#ffcb5b','#ff855b'
    s=['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1240 810" width="1240" height="810">',
       '<title>BAMBAM A0.1 · Waveforms, fold curves and mono jack</title>',
       '<rect width="1240" height="810" fill="#102122"/>']
    def txt(x,y,t,size=15,color=ink,anchor='start',bold=False):
        face='Helvetica,Arial,sans-serif' if bold else 'Menlo,monospace'
        s.append(f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-family="{face}" font-size="{size}" font-weight="{700 if bold else 400}" fill="{color}">{escape(t)}</text>')
    def graph(x,y,w,h,xt,yt):
        def X(v):return x+w*(v-xt[0])/(xt[-1]-xt[0])
        def Y(v):return y+h*(yt[-1]-v)/(yt[-1]-yt[0])
        s.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="#071919"/>')
        for u in xt:
            s.append(f'<path d="M {X(u)} {y}v{h}" stroke="#284345"/>')
            txt(X(u),y+h+22,str(u),14,dim,'middle')
        for u in yt:
            c='#537371' if u==0 else '#284345'
            s.append(f'<path d="M {x} {Y(u)}h{w}" stroke="{c}"/>')
            txt(x-11,Y(u)+5,str(u),14,dim,'end')
        def line(points,color,weight=2):
            co=' '.join(f'{X(a):.2f},{Y(b):.2f}' for a,b in points if xt[0]<=a<=xt[-1])
            s.append(f'<polyline points="{co}" stroke="{color}" stroke-width="{weight}" fill="none" stroke-linejoin="round"/>')
        return line
    txt(42,40,'BAMBAM    /    A0.1',17,mint)
    txt(1196,40,'NGSPICE    /    NOMINAL MODELS    /    SIMULATION',15,dim,'end')
    txt(42,94,'One short trigger, two analog voices',33,ink,bold=True)
    txt(1196,92,'2 ms at 3.3 V    /    Time in ms',15,dim,'end')
    txt(72,134,'A   PUNCH   /   SRC_A',16,gold)
    txt(377,134,'B   BASS   /   SRC_B',16,mint)
    txt(1196,134,'Before the envelope VCAs   ·   V',14,dim,'end')
    line=graph(72,150,1116,222,list(range(0,161,20)),[-4,-2,0,2,4])
    for j,color in [(2,mint),(1,gold)]:
        line([(1000*r[0],r[j]) for r in strike[::6]],color,2.4)
    txt(42,455,'Reanimator',26,ink,bold=True)
    txt(594,455,'F_RAW vs F_SUM   /   V',14,dim,'end')
    txt(650,455,'Switched mono',26,ink,bold=True)
    txt(1196,455,'Jack vs SIDE_N   /   V',14,dim,'end')
    txt(74,492,'m = −1',15,gold)
    txt(179,492,'m = 0',15,ink)
    txt(274,492,'m = +1',15,mint)
    txt(594,492,'Bias off',14,dim,'end')
    line=graph(72,510,514,184,[-2,-1,0,1,2],[-2,-1,0,1,2])
    for i,c in [(1,gold),(7,mint),(4,ink)]:
        line([(x,y) for x,y,_ in folder[i*2881:(i+1)*2881:2]],c,2.3)
    txt(681,492,'LEFT',15,gold)
    txt(771,492,'RIGHT',15,mint)
    txt(875,492,'L/M ALONE',15,ink)
    txt(1196,492,'100 kΩ',14,dim,'end')
    line=graph(680,510,508,184,[-4,-2,0,2,4],[-1,0,1,2,3,4])
    for tab,j,c in [(stereo,2,gold),(stereo,3,mint),(mono,2,ink)]:
        line([(r[0],r[j]) for r in tab],c,2.4)
    txt(42,773,'Traces from the KiCad netlists. Ideal pulse, generic amplifiers and diodes. Physical tolerances and recovery remain untested.',14,dim)
    out.write_text('\n'.join(s+['</svg>'])+'\n')
