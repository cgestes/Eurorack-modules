#pragma once
#include "encoder.h"

namespace rastouille {

// Capture every generated sample, including sub-frame envelopes. Only send
// one small snapshot per 20 ms to the display core, independently of SPI.
struct Trace {
    float low = unipolarEnvelopes ? 10 : 5, high = unipolarEnvelopes ? -10 : -5, last = 0;
    bool edge = false;
    void add(float v, bool triggered) {
        if (v < low) low = v;
        if (v > high) high = v;
        last = v;
        edge |= triggered;
    }
};
struct Snapshot {
    static constexpr int LiveShape = -3; // Held channel + EDIT, no pending change.
    Trace traces[4];
    Controls controls[4];
    int division[4] = {-1,-1,-1,-1};
    unsigned duration[4] = {};
    float firstPeak[4] = {};
    int notes[4] = {-128,-128,-128,-128};
    float pitchIn[4] = {};
    void timing(int i, const Voice &v) {
        const auto &c=controls[i];
        notes[i]=v.quant.note;
        pitchIn[i]=v.quant.input;
        firstPeak[i]=v.contour.firstPeak(effective(c).shape,c.bank());
        bool active=c.mode==v.last && c.resetOnly==v.resetting;
        division[i] = !active ? -1 : c.mode==Ping ? v.ping.slot : v.period ? v.division : -1;
        duration[i] = active && c.mode==Ping ? v.ping.duration() : 0;
    }
    int focus = -1, knob = -1;
    Editor editor;
    void meta(int i, const Controls &c, const Voice &v) {
        controls[i] = c;
        timing(i,v);
    }
};
constexpr unsigned samplesPerColumn = sampleRate/50;
constexpr int columns = 120;
constexpr int width = 320, height = 172;

// 5x7 column masks, low bit at top. Uppercase, numerals and units.
inline const uint8_t *glyph(char ch) {
    static constexpr uint8_t font[][5] = {
        {62,81,73,69,62},{0,66,127,64,0},{98,81,73,73,70},{34,65,73,73,54},
        {24,20,18,127,16},{39,69,69,69,57},{62,73,73,73,50},{1,113,9,5,3},
        {54,73,73,73,54},{38,73,73,73,62},
        {126,9,9,9,126},{127,73,73,73,54},{62,65,65,65,34},{127,65,65,34,28},
        {127,73,73,73,65},{127,9,9,9,1},{62,65,73,73,122},{127,8,8,8,127},
        {0,65,127,65,0},{32,64,65,63,1},{127,8,20,34,65},{127,64,64,64,64},
        {127,2,12,2,127},{127,4,8,16,127},{62,65,65,65,62},{127,9,9,9,6},
        {62,65,81,33,94},{127,9,25,41,70},{38,73,73,73,50},{1,1,127,1,1},
        {63,64,64,64,63},{31,32,64,32,31},{63,64,56,64,63},{99,20,8,20,99},
        {3,4,120,4,3},{97,81,73,69,67},
        {8,8,42,8,8},{34,20,8,20,34},{8,8,8,8,8},{8,8,62,8,8},
        {0,96,96,0,0},{99,19,8,100,99},{8,8,42,28,8},
        {124,4,120,4,120},{72,84,84,84,36},{68,100,84,76,68},{0,0,0,0,0}
    };
    if (ch >= '0' && ch <= '9') return font[ch-'0'];
    if (ch >= 'A' && ch <= 'Z') return font[ch-'A'+10];
    static constexpr uint8_t sharp[]={20,127,20,127,20};
    if(ch=='#') return sharp;
    const char marks[] = "/x-+.%>msz";
    int k = 0;
    while (marks[k] && ch != marks[k]) ++k;
    return font[36+k];
}

// No heap, format library or floating point printf in the display task.
struct Label {
    char text[24] = {};
    int n = 0;
    Label &put(char c) {
        if (n < 23) { text[n++] = c; text[n] = 0; }
        return *this;
    }
    Label &add(const char *s) { while (*s) put(*s++); return *this; }
    Label &number(int x) {
        if (x >= 10) number(x/10);
        return put('0'+x%10);
    }
    Label &signedNumber(int x) {
        if(x<0) put('-');
        else if(x>0) put('+');
        return number(x<0?-x:x);
    }
    Label &pitch(int n) {
        if (n==Quantizer::none) return add("--");
        int oct=(n+60)/12-2;
        add(noteNames[chroma(n)]);
        if(oct<0) put('-');
        return number(oct<0?-oct:oct);
    }
    Label &volts(float v) {
        int x = int(__builtin_fabsf(v)*10+.5f);
        if (x) put(v<0 ? '-' : '+');
        return number(x/10).put('.').number(x%10).put('V');
    }
};
inline Label pace(const Controls &c, int slot) {
    Label out;
    if (c.mode==Processor) return out.add(c.hold ? "HOLD" : "LIVE");
    float rate = effective(c).rate;
    if (c.mode == Ping) {
        if (slot < 0) return out.add("WAIT");
        int r=pingRates[slot];
        out.put(r<0 ? '/' : 'x').number(r<0 ? -r : r);
    } else if (c.mode == Envelope) {
        int ms = int(8000*exp2f(-10*rate)+.5f);
        if (ms < 1000) out.number(ms).add("ms");
        else out.number(ms/1000).put('.').number(ms/100%10).put('s');
    } else if (slot >= 0) {
        static constexpr const char *names[] = {"/8","/4","/2","x1","x2","x3","x4"};
        out.add(names[slot]);
    } else {
        float hz = exp2f(10*rate-6);
        if (hz < 1) {
            int tenths = int(10/hz+.5f);
            out.number(tenths/10).put('.').number(tenths%10).put('s');
        } else if (hz < 9.95f) {
            int tenths = int(hz*10+.5f);
            out.number(tenths/10).put('.').number(tenths%10).add("Hz");
        } else out.number(int(hz+.5f)).add("Hz");
    }
    return out;
}
constexpr uint16_t rgb(unsigned hex) {
    return ((hex>>8)&0xf800) | ((hex>>5)&0x07e0) | ((hex>>3)&0x001f);
}
constexpr uint16_t ink = rgb(0x050a10), white = rgb(0xf7fbf9), gray = rgb(0xa6b8bf);
constexpr uint16_t colors[] = {rgb(0x58f6bb), rgb(0xff8673), rgb(0xffc252), rgb(0x71cbff), rgb(0xd7a5ff)};

struct Screen {
    uint16_t pixels[height*width];
    Trace history[4][columns] = {};
    int write = 0, count = 0, flash[4] = {};
    void push(const Snapshot &s) {
        for (int i=0; i<4; ++i) {
            history[i][write] = s.traces[i];
            if (unipolarEnvelopes) {
                // Map the selected range to the graph. A mode change can leave both
                // ranges in one column, so clamp display coordinates only.
                auto &t=history[i][write];
                const float center=tenVolt(s.controls[i].mode) ? 5.f : 0.f;
                const float scale=s.controls[i].wideModulation() ? .5f : 1.f;
                t.high=clip((t.high-center)*scale,-5,5);
                t.low=clip((t.low-center)*scale,-5,5);
                t.last=clip((t.last-center)*scale,-5,5);
            }
            if (s.traces[i].edge) flash[i] = 5;
            else if (flash[i]) --flash[i];
        }
        write = (write+1)%columns;
        if (count < columns) ++count;
    }
    void rect(int x, int y, int w, int h, uint16_t color) {
        for (int row=y; row<y+h; ++row)
            for (int col=x; col<x+w; ++col)
                pixels[row*width+col] = color;
    }
    void text(int x, int y, const char *s, int size, uint16_t color, int glyphHeight=0) {
        if (!glyphHeight) glyphHeight=7*size;
        for (; *s; ++s,x+=6*size) {
            const uint8_t *mask = glyph(*s);
            for (int col=0; col<5; ++col)
                for (int row=0; row<7; ++row) {
                    if (!(mask[col] & (1<<row))) continue;
                    int top=(row*glyphHeight+3)/7;
                    int bottom=((row+1)*glyphHeight+3)/7;
                    rect(x+col*size,y+top,size,bottom-top,color);
                }
        }
    }
    void right(int end, int y, const Label &line, int size, uint16_t color, int glyphHeight=0) {
        text(end-(line.n*6-1)*size,y,line.text,size,color,glyphHeight);
    }
    void graph(int i, int x, int center, int scale, int range, uint16_t color) {
        rect(x,center,columns*scale,1,rgb(0x314047));
        for (int grid=0; grid<columns; grid+=25)
            for (int y=center-range; y<=center+range; y+=5)
                rect(x+grid*scale,y,1,1,rgb(0x2b4146));
        int tail = center;
        for (int j=columns-count; j<columns; ++j) {
            auto &t = history[i][(write+j)%columns];
            int top = center-int(t.high*range*.2f);
            int bottom = center-int(t.low*range*.2f);
            if (j != columns-count) {
                if (tail < top) top = tail;
                if (tail > bottom) bottom = tail;
            }
            rect(x+j*scale,top-1,scale,bottom-top+3,color);
            tail = center-int(t.last*range*.2f);
        }
    }
    static constexpr const char *modes[] = {"LFO","AD","RND","PING","CV"};
    // Draw recognisable examples with local oscillators. Neither browsing nor
    // LCD refresh may advance a playing voice or its random sequence.
    void icon(int x,int y,int w,Mode mode,int index,uint16_t color) {
        Motion osc{127};
        EnvelopeShape env{84};
        ShapeSet bank;
        if (index>=0 && (mode==Wave || isEnvelope(mode))) bank.index=index;
        osc.from=-.8f; osc.to=.9f;
        env.skew=.92f; env.weight=.64f;
        const int steps[]={4,14,7,18,11,3,13};
        int previous=0;
        for (int k=0;k<w;k++) {
            float t=float(k)/(w-1);
            int h;
            if (mode==Random) {
                const int count=index ? index : 7;
                h=steps[(k*count/w)%7];
            }
            else if (mode==Processor) h=index ? 2+5*(k*4/w) : int(2+16*t);
            else if (mode==Wave) {
                float val=osc.tick(t,.33333f,0,bank,false);
                h=int(10+9*val);
            } else if (mode==Ping && index<0) h=int(18*env.render(wrapUnit(t*2),.23f,0,ShapeSet{}));
            else h=int(18*env.render(t,.31f,50,bank));
            if (!k) previous=h;
            int a=h>previous?h:previous, b=h<previous?h:previous;
            rect(x+k,y+19-a,1,a-b+2,color);
            previous=h;
        }
    }
    void tile(int x,int y,int w,const char *name,Mode mode,int shape,bool chosen,bool focus) {
        const auto color=colors[mode],bg=rgb(0x132229);
        const uint16_t pen=chosen&&focus ? ink : color;
        rect(x,y,w,48,chosen ? color : bg);
        if (chosen && !focus) rect(x+2,y+2,w-4,44,ink);
        icon(x+6,y+4,w-12,mode,shape,pen);
        int n=0;
        while (name[n]) ++n;
        text(x+(w-12*n+2)/2,y+29,name,2,chosen ? pen : white);
    }
    void drawPicker(const Snapshot &s, bool live=false) {
        auto p=s.editor.picker;
        const int i=s.editor.selected;
        if (live) {
            p.chooseMode(s.controls[i].mode,s.controls[i]);
            p.row=Picker::Shapes;
        }
        const uint16_t color=colors[p.mode];
        const bool top=p.row==Picker::Modes;
        Label title,option,hint;
        title.number(i+1).put(' ').add(top ? "MODE" : p.rowName());
        text(14,15,title.text,2,color);
        option.add(modes[p.mode]).add(" - ");
        if (p.mode==Processor) option.add(p.shape ? "HOLD" : "LIVE");
        else if (p.mode==Random) {
            if (p.shape) option.number(p.shape).add(p.shape==1 ? " STEP" : " STEPS"); else option.add("FREE");
        } else option.add((p.mode==Wave ? oscNames : envNames)[p.shape]);
        right(305,15,option,2,white);
        for (int k=0;k<ModeCount;k++)
            tile(11+k*60,35,58,modes[k],Mode(k),k==Ping ? -1 : 0,k==p.mode,top);
        // The random loop row is a five-position window around the draft.
        const int count=p.mode==Random ? 5 : p.options(), step=300/count;
        for (int k=0;k<count;k++) {
            const int pos=p.mode==Random ? wrap(p.shape+k-2,p.options()) : k;
            Label label;
            if (p.mode==Random) {
                if (pos) label.number(pos); else label.add("FREE");
            } else if (p.mode==Processor) label.add(pos ? "HOLD" : "LIVE");
            else label.add(pos ? (p.mode==Wave ? oscShort : envShort)[pos] : "STD");
            tile(11+k*step,89,step-2,label.text,p.mode,pos,pos==p.shape,!top);
        }
        if (live) {
            text(15,145,"LIVE",2,color);
            text(127,145,"RELEASE TO EXIT",2,white);
            return;
        }
        hint.add("TAP ").number(i+1).put(' ').add(top ? p.rowName() : "MODE");
        text(15,145,hint.text,2,color);
        text(187,145,"PUSH APPLY",2,white);
    }
    static constexpr const char *target[] = {"RATE","SHAPE","LEVEL"};

    void drawPitch(const Snapshot &s,int i,int field) {
        auto &c=s.controls[i];
        auto &q=c.pitch;
        auto color=colors[c.mode];
        Label tag,key,detail,voltage;
        tag.number(i+1).put(' ').add(modes[c.mode]);
        text(17,10,tag.text,3,color);
        key.add(noteNames[q.root]).put(' ').add(scaleNames[q.scale]);
        right(302,13,key,2,white);
        int note=s.notes[i];
        Label name;
        name.pitch(q.scale?note:Quantizer::none);
        text(18,44,name.text,5,white);
        voltage.volts(s.pitchIn[i]).add(" > ");
        int mv=int(__builtin_fabsf(s.traces[i].last)*1000+.5f);
        if(s.traces[i].last<0) voltage.put('-');
        voltage.number(mv).add("mV");
        right(302,57,voltage,2,gray);
        for(int k=0;k<12;++k) {
            int x=17+k*24;
            bool hit=q.scale && note!=Quantizer::none && chroma(note)==k;
            bool on=q.allows(k);
            rect(x,91,21,30,hit?white:on?color:rgb(0x27363c));
            char letter[]={noteNames[k][0],0};
            text(x+5,99,letter,2,on?ink:gray,14);
            if(noteNames[k][1]) rect(x+15,93,4,4,on?ink:gray);
            if(k==q.root) rect(x,125,21,3,color);
        }
        switch(field) {
        case QEnable: detail.add(q.scale ? "LEFT OFF   PUSH SCALE" : "Q OFF   RIGHT ON");break;
        case QScale: detail.add("SCALE  ").add(scaleNames[q.scale]);break;
        case QRoot: detail.add("ROOT  ").add(noteNames[q.root]);break;
        case QOctave: detail.add("OCTAVE  ").signedNumber(q.octave);break;
        case QDegree: detail.add("DEGREE  ").signedNumber(q.degree);break;
        case QHysteresis: detail.add("HYST  ").number(q.hysteresis).add(" CENTS");break;
        case QDelay: detail.add("DELAY  ").number(q.delayMs).add("ms");break;
        default:
            if(c.mode==Processor && s.knob==Rate) detail.add("GLIDE ").number(glideTime(c.pot[Rate])).add("ms/V");
            else if(c.mode==Processor && s.knob==Shape) detail.add("SHIFT ").signedNumber(transposeSteps(c.pot[Shape])).add(" ST");
            else if(s.knob==Level) detail.add("LEVEL ").signedNumber(int(effective(c).level*100)).put('%');
            else detail.add("DEG ").signedNumber(q.degree).add("   OCT ").signedNumber(q.octave);
        }
        text(17,140,detail.text,detail.n>16?2:3,color);
    }

    void drawEditor(const Snapshot &s) {
        const auto &e = s.editor;
        int i = e.selected;
        const Controls &c = s.controls[i];
        if(e.field>=QEnable) {drawPitch(s,i,e.field);return;}
        uint16_t color = colors[c.mode];
        Label title;
        title.number(i+1).put(' ').add(modes[c.mode]);
        text(21,10,title.text,title.n>5?2:3,color,21);
        graph(i,117,20,1,13,color);
        auto time = pace(c,s.division[i]);
        int size = time.n>3 ? 2 : 3;
        text(301-(time.n*6-1)*size,10,time.text,size,white,21);
        // Keep the trace visible and leave room around the highlighted row.
        bool sixRows = c.hasShapes();  // Last row is either a control or a hint.
        bool sevenRows = c.canWiden() && sixRows;
        int pitch = sevenRows ? 19 : (sixRows || c.canWiden()) ? 22 : 25;
        auto row = [&](int field, const char *name, const Label &value) {
            int top = (sixRows ? 35 : 39) + fieldRow(c,field)*pitch;
            int h = sevenRows ? 15 : pitch==22 ? 17 : 21;
            bool active = e.field == field;
            if (active) rect(14,top,292,pitch,color);
            text(21,top+2,name,3,active?ink:gray,h);
            right(299,top+2,value,3,active?ink:white,h);
        };
        Label sound,source,route,depth,link;
        if (c.mode==Processor) {
            int k=sourceFor(i,c);
            row(Performance,"OFFSET",sound.volts(.1f*c.offset));
            row(Source,"INPUT",source.add(k<4?"CV ":"OUT ").number(k%4+1));
            row(Destination,"CAPTURE",route.add(c.hold?"HOLD":"LIVE"));
            if(c.pitch.scale) {
                Label info;
                info.add("GLIDE ").number(glideTime(c.pot[Rate])).add("ms/V  SHIFT ").signedNumber(transposeSteps(c.pot[Shape]));
                text(21,124,info.text,2,gray);
                text(21,146,scaleNames[c.pitch.scale],2,color);
                return;
            }
            Label timing;
            timing.add("RISE ").number(slewMs(c.pot[Rate])).add("  FALL ").number(slewMs(c.pot[Shape])).add("ms");
            text(21,124,timing.text,2,gray);
            text(21,146,c.hold?"TRIG SAMPLES INPUT":"LIVE INPUT",2,gray);
            return;
        }
        if (c.mode==Wave) row(Performance,"PHASE",sound.number(c.phaseDegrees).add(" DEG"));
        if (isEnvelope(c.mode)) {
            if (!c.curve) sound.add("LINEAR");
            else sound.put(c.curve>0?'+':'-').number(c.curve>0?c.curve:-c.curve).put('%');
            row(Performance,"CURVE",sound);
        }
        if (c.mode==Random) {
            if (!c.loop) sound.add("FREE");
            else sound.number(c.loop).add(c.loop==1?" STEP":" STEPS");
            row(Performance,"LOOP",sound);
        }
        if (c.hasShapes()) {
            Label shape;
            row(Variation,"SHAPE",shape.add(c.modelName()));
        }
        row(Source,"CV IN",source.number(sourceFor(i,c)+1).put(' ').volts(c.cv));
        row(Destination,"TARGET",route.add(target[c.target]));
        row(Depth,"DEPTH",depth.put(c.amount<0?'-':'+').number(c.amount<0?-c.amount:c.amount).put('%'));
        if (canLink(s.controls,i)) {
            if (c.link == Jack) link.add(c.mode==Ping ? "CYCLE" : "JACK");
            else link.number(i).add(c.link==EndRise?" EOR":" EOF");
            row(Chain,c.mode==Ping ? "START" : "LINK",link);
        } else if (!isEnvelope(c.mode)) {
            row(Chain,"TRIG",link.add(c.resetOnly ? "RESET" : "SYNC"));
#ifdef RASTOUILLE_ENV10
            if (c.canWiden()) {
                Label range;
                row(OutputRange,"RANGE",range.add(c.wide ? "+/-10V" : "+/-5V"));
            }
#endif
        } else if (c.mode==Ping) {
            text(21,149,"NEXT AFTER DEPTH  TAP",2,gray);
        } else {
            text(21,149,"PUSH NEXT   HOLD HOME",2,gray);
        }
    }

    void draw(const Snapshot &s) {
        rect(0,0,width,height,ink);
        if (s.editor.picker.row) { drawPicker(s); return; }
        if (s.focus>=0 && s.knob==Snapshot::LiveShape) { drawPicker(s,true); return; }
        if (s.editor.tapping) {
            int i=s.editor.selected;
            Label title;
            text(22,20,title.number(i+1).add(" PING").text,3,colors[Ping]);
            right(298,20,pace(s.controls[i],s.division[i]),3,white);
            graph(i,40,78,2,25,colors[Ping]);
            text(22,128,"TAP EDIT   TURN TO EXIT",2,white);
            return;
        }
        if (s.editor.field>=0) { drawEditor(s); return; }
        if (s.focus < 0) {
            for (int i=0; i<4; ++i) {
                int y = 43*i;
                auto &c = s.controls[i];
                auto color = colors[c.mode];
                char id[] = {char('1'+i),0};
                if (i) rect(14,y,292,1,rgb(0x26373e));
                rect(18,y+8,25,28,flash[i]?white:color);
                text(23,y+11,id,3,ink);
                if (i==s.editor.selected)
                    for (int k=0;k<6;++k) rect(8+k,y+15+k,1,13-2*k,white);
                if (c.muted) {
                    rect(18,y+8,25,28,rgb(0x334049));
                    text(23,y+11,id,3,gray);
                    text(49,y+14,modes[c.mode],2,gray);
                    rect(117,y+21,120,1,gray);
                    text(254,y+14,"MUTE",2,colors[Envelope]);
                    continue;
                }
                if (c.model()) {
                    text(49,y+5,modes[c.mode],2,color);
                    text(49,y+23,c.shortName(),2,white,c.wideModulation()?9:14);
                } else text(49,y+11,modes[c.mode],c.mode==Ping?2:3,color,21);
                if ((c.mode==Wave || c.mode==Random) && c.resetOnly) text(104,y+14,"R",2,white);
                if (c.link != Jack) {
                    int d = c.link==EndRise ? -1 : 1;
                    rect(103,y+12,3,19,white);
                    for (int k=1; k<=5; ++k) {
                        rect(103-k,y+20+d*(9-k),3,3,white);
                        rect(103+k,y+20+d*(9-k),3,3,white);
                    }
                }
                if (c.wideModulation()) text(49,y+33,"+/-10V",1,color);
                if (c.pitch.scale) text(240,y+5,"Q",1,color);
                graph(i,117,y+21,1,15,color);
                auto time = c.pitch.scale ? Label{}.pitch(s.notes[i]) : pace(c,s.division[i]);
                int size = time.n>3 ? 2 : 3;
                text(301-(time.n*6-1)*size,y+11,time.text,size,white,21);
            }
            return;
        }
        int i = s.focus;
        auto &c = s.controls[i];
        if (s.knob==-1) {
            Label hint;
            text(22,18,hint.number(i+1).put(' ').add(modes[c.mode]).text,3,colors[c.mode]);
            Label shape;
            if (c.muted) shape.add("MUTE");
            else if (c.hasShapes()) shape.add(c.modelName());
            else if (c.mode==Processor) shape.add(c.hold?"HOLD":"LIVE");
            else if (c.loop) shape.number(c.loop).add(c.loop==1 ? " STEP" : " STEPS"); else shape.add("FREE");
            right(298,18,shape,2,white);
            graph(i,40,74,2,24,colors[c.mode]);
            text(22,114,"TAP AGAIN  MODE + SHAPE",2,white);
            Label hold;
            text(22,140,hold.add("HOLD ").number(i+1).add("  Q   +EDIT MUTE").text,2,gray);
            return;
        }
        if(c.pitch.scale && s.knob!=-2) {drawPitch(s,i,-1);return;}
        auto p = effective(c);
        auto color = colors[c.mode];
        Label title, voltage, detail, route, cv;
        title.number(i+1).put(' ').add(modes[c.mode]);
        if (c.model()) title.put(' ').add(c.shortName());
        else if (c.link != Jack) title.put(' ').number(i).add(c.link==EndRise?"EOR":"EOF");
        if (c.mode==Ping && c.link==Jack && !c.model()) title.put(' ').add(pace(c,s.division[i]).text);
        if ((c.mode==Wave || c.mode==Random) && c.resetOnly) title.add(" R");
        text(21,11,title.text,title.n>10 ? 2 : 3,color,21);
        right(299,11,voltage.volts(s.traces[i].last),3,white);
        // Keep the follower's timing visible while playing the first channel.
        if (c.mode==Ping && i<3 && s.controls[i+1].link!=Jack && s.knob!=Level) {
            for (int j=0; j<2; ++j) {
                int row=52+31*j;
                auto tint=colors[s.controls[i+j].mode];
                char number[] = {char('1'+i+j),0};
                text(20,row-7,number,2,tint);
                graph(i+j,40,row,2,12,tint);
            }
        } else graph(i,40,67,2,24,color);
        if (s.knob==-2) {
            int amount=c.bank().value();
            detail.add(c.modelName());
            if (c.model()) {
                detail.put(' ');
                if (isEnvelope(c.mode) && c.model()==Ratchet) detail.number(repeats(amount)).add(" HITS");
                else if (c.mode==Wave && c.model()==Steps) {
                    if (amount) detail.number(levels(amount)).add(" LVL");
                    else detail.add("OFF");
                } else detail.number(amount).put('%');
            }
            text(21,104,detail.text,3,white);
            text(21,143,"HOLD KEY + TURN EDIT",2,gray);
            return;
        }
        if (c.mode==Processor && s.knob!=Level) {
            if (s.knob==Rate || s.knob==Shape)
                detail.add(s.knob==Rate ? "RISE " : "FALL ").number(slewMs(c.pot[s.knob])).add("ms");
            else detail.add("OFFSET ").volts(.1f*c.offset);
        } else if (c.mode == Ping && s.knob != Level) {
            unsigned ms=(s.duration[i]+4)/8;
            if (!ms) detail.add("NEED TWO PINGS");
            else if (s.knob==Shape) {
                int pct=int(100*s.firstPeak[i]+.5f);
                detail.add("PEAK ").number(pct).put('%');
                if (ms<10000) detail.put(' ').number(int(ms*s.firstPeak[i]+.5f)).add("ms");
            } else {
                detail.add(pace(c,s.division[i]).text).add("  ").number(ms).add("ms");
            }
        } else if (c.mode == Envelope && s.knob != Level) {
            float ms = 8000*exp2f(-10*p.rate);
            int attack = int(ms*s.firstPeak[i]+.5f);
            if (c.model() && s.knob==Rate) detail.add("TOTAL ").number(int(ms+.5f)).add("ms");
            else if (c.model()) detail.add("PEAK ").number(attack).add("ms");
            else detail.put('A').number(attack).add(" D").number(int(ms+.5f)-attack).add("ms");
        } else if (s.knob == Level) {
            if (tenVolt(c.mode)) detail.add("PEAK ").volts(10*p.level);
            else if (c.wideModulation()) detail.add("LEVEL ").volts(10*p.level);
            else detail.add("LEVEL ").put(p.level < 0 ? '-' : '+')
                .number(int(__builtin_fabsf(p.level)*100+.5f)).put('%');
        } else if (s.knob == Shape) {
            detail.add(c.mode==Random ? "GLIDE " : "SHAPE ").number(int(p.shape*100+.5f)).put('%');
        } else {
            detail.add("RATE ").add(pace(c,s.division[i]).text);
        }
        text(21,104,detail.text,3,white);
        rect(20,134,280,1,rgb(0x314047));
        if (c.mode==Processor) {
            int k=sourceFor(i,c);
            route.add(k<4?"CV":"OUT").number(k%4+1).add(c.hold?" HOLD":" LIVE");
        } else route.add("CV").number(sourceFor(i,c)+1).put('>').add(target[c.target]);
        text(21,142,route.text,3,color);
        right(299,142,cv.volts(c.cv),3,gray);
    }
};
}
