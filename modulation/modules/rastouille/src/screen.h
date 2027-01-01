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
    static constexpr int LiveShape = -3; // Held channel + EDIT, live variation.
    enum Notice { NoNotice, NoticeUnlinked, NoticeRouted, NoticeLinked };
    Trace traces[4];
    Controls controls[4];
    int division[4] = {-1,-1,-1,-1};
    unsigned duration[4] = {};
    unsigned pingInterval[4] = {};
    bool pingArmed[4] = {};
    float firstPeak[4] = {};
    int notes[4] = {-128,-128,-128,-128};
    float pitchIn[4] = {};
    // Phase is only a cursor. The display core computes the whole contour,
    // including the part of an envelope that has not played yet.
    float position[4] = {-1,-1,-1,-1};
    float motionA[4] = {}, motionB[4] = {};
    unsigned cycle[4] = {};
    void timing(int i, const Voice &v) {
        const auto &c=controls[i];
        notes[i]=v.quant.note;
        pitchIn[i]=v.quant.input;
        firstPeak[i]=v.contour.firstPeak(effective(c).shape,c.bank());
        bool active=c.mode==v.last && c.resetOnly==v.resetting;
        division[i] = !active ? -1 : c.mode==Ping ? v.ping.slot : v.period ? v.division : -1;
        duration[i] = active && c.mode==Ping ? v.ping.duration() : 0;
        pingInterval[i] = active && c.mode==Ping ? v.ping.interval : 0;
        pingArmed[i] = active && c.mode==Ping && v.ping.armed;
        position[i]=-1;
        if (active && c.mode==Wave) {
            position[i]=v.phase/full;
            motionA[i]=v.motion.from;
            motionB[i]=v.motion.to;
            cycle[i]=v.motion.cycle;
        } else if (active && isEnvelope(c.mode) && v.running) {
            motionA[i]=v.contour.weight;
            motionB[i]=v.contour.skew;
            if (c.mode==Envelope) position[i]=v.phase/full;
            else if (c.link==Jack && v.ping.span) {
                position[i]=v.ping.stride>1 ? float(v.ping.within)/v.ping.interval :
                                               float(v.ping.position)/v.ping.span;
            }
            else if (c.link!=Jack && v.shotLength) position[i]=float(v.shotAge)/v.shotLength;
        }
    }
    int focus = -1, knob = -1;
    bool pinned = false;
    int holding = -1;
    unsigned holdMs = 0;
    int notice = NoNotice;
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
    static constexpr uint8_t colon[]={0,54,54,0,0};
    static constexpr uint8_t leftArrow[]={8,28,42,8,8};
    if(ch=='#') return sharp;
    if(ch==':') return colon;
    if(ch=='<') return leftArrow;
    const char marks[] = "/x-+.%>msz";
    int k = 0;
    while (marks[k] && ch != marks[k]) ++k;
    return font[36+k];
}

// No heap, format library or floating point printf in the display task.
struct Label {
    char text[32] = {};
    int n = 0;
    Label &put(char c) {
        if (n < 31) { text[n++] = c; text[n] = 0; }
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
    void text(int x, int y, const char *s, int size, uint16_t color, int glyphHeight=0, int step=0) {
        if (!glyphHeight) glyphHeight=7*size;
        if (!step) step=6*size;
        for (; *s; ++s,x+=step) {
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
    void graph(int i, int x, int center, int scale, int range, uint16_t color, int baseline=-1) {
        rect(x,baseline<0 ? center : baseline,columns*scale,1,rgb(0x314047));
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
    static Label variation(const Controls &c) {
        Label l;
        if (c.mode==Processor) l.add(c.hold?"HOLD":"LIVE");
        else if (c.mode==Random) {
            if (c.loop) l.number(c.loop).add(c.loop==1?" STEP":" STEPS");
            else l.add("FREE");
        } else l.add(c.modelName());
        return l;
    }
    static const char *action(const Controls &c) {
        static constexpr const char *lfo[]={
            "REPEATS CONTINUOUSLY","FOLDS PEAKS BACK IN","STEPS BETWEEN LEVELS",
            "BENDS THE CYCLE SPEED","MORPHS OVER FOUR CYCLES","DRIFTS BETWEEN SHAPES"};
        static constexpr const char *ad[]={
            "ONE SHOT PER TRIGGER","BENDS ATTACK AND DECAY","TWO HITS PER TRIGGER",
            "REPEATS WITHIN ONE HIT","SIX DECAYING BOUNCES","EACH HIT VARIES"};
        if (c.mode==Wave) return lfo[c.model()];
        if (c.mode==Envelope) return ad[c.model()];
        if (c.mode==Ping) return c.link==Jack ? "CYCLES WITH THE CLOCK" : "CLOCK SETS SHOT LENGTH";
        if (c.mode==Random) return c.loop ? "REPEATS RANDOM VALUES" : "PICKS NEW RANDOM VALUES";
        return c.hold ? "SAMPLES CV ON TRIGGER" : c.pitch.scale ? "SNAPS CV TO SCALE" : "FOLLOWS INCOMING CV";
    }
    void center(int x,int y,const char *label,int size,uint16_t color) {
        int n=0;
        while (label[n]) ++n;
        text(x-3*size*n+size/2,y,label,size,color);
    }
    // A full cycle remains visible even at zero level, while muted or waiting
    // for a trigger. The overview scopes and OUT readout carry the live volts.
    // Random and CV use repeatable examples, never guesses at future inputs.
    void curve(const Snapshot &s,int i,const Controls &c,int y,int h,bool draft) {
        const auto color=colors[c.mode];
        const auto a=effective(c);
        const bool env=isEnvelope(c.mode), cv=c.mode==Processor;
        constexpr int left=12,w=296;
        const int half=(h-10)/2,axis=y+5+half;
        const int zero=env ? axis+(a.level<0 ? -half : half) : axis;
        const uint16_t fills[]={rgb(0x10392f),rgb(0x41232a),rgb(0x3d301b),rgb(0x132f47),rgb(0x302447)};
        rect(left,y,w,h,rgb(0x0b161f));
        for (int j=1;j<8;j++)
            for (int k=3;k<h;k+=5) rect(left+j*w/8,y+k,1,1,rgb(0x34434c));
        rect(left,zero,w,1,rgb(0x46525b));

        Motion osc{0x75ed123u};
        EnvelopeShape contour{0x8521a7u};
        osc.from=-.8f; osc.to=.9f;
        contour.skew=.88f; contour.weight=.55f;
        const bool playing=!draft && s.position[i]>=0;
        if (playing && c.mode==Wave) {
            osc.cycle=s.cycle[i];
            osc.from=s.motionA[i]; osc.to=s.motionB[i];
        } else if (playing && env) {
            contour.weight=s.motionA[i]; contour.skew=s.motionB[i];
        }
        // Display a clock interval for multiplied PINGs and one whole
        // envelope for divided ones. Ticks at the upper edge mark beats.
        int cycles=c.mode==Wave ? 2 : 1, beats=1;
        if (c.mode==Ping && c.link==Jack) {
            int slot=!draft && s.division[i]>=0 ? s.division[i] : int(a.rate*pingSlots);
            int r=pingRates[bound(slot,0,pingSlots-1)];
            if (r<0) beats=-r;
            else { cycles=r; if (r==1) cycles=beats=2; }
        }
        if (c.mode==Wave && (c.model()==Morph || c.model()==Drift)) cycles=draft?4:1;
        if (env || (cv && c.hold)) {
            int n=cv ? 6 : beats;
            for (int j=0;j<n;j++) rect(left+w*j/n,y,5,4,white);
        }
        if (c.mode==Random && c.loop) rect(left+w/2-2,y,5,4,white);
        int cursor=-1,dot=0;
        if (playing && (env || c.mode==Wave)) {
            float t=clip(s.position[i]);
            if (c.mode==Wave && cycles==2) t=(t+(s.cycle[i]&1))*.5f;
            if (c.mode==Ping && beats==2 && cycles==2) t*=.5f;
            cursor=int(t*(w-1)+.5f);
        }
        constexpr float random[]={-.68f,.6f,.22f,-.89f,.88f,-.25f,.37f,.09f,-.56f,.71f,-.27f,.87f,.11f,-.33f,.57f,-.82f};
        int steps=c.loop ? 2*c.loop : 10;
        int previous=zero;
        float held=0, response=0;
        Quantizer example;
        for (int k=0;k<w;k++) {
            float t=float(k)/w, p=wrapUnit(t*cycles);
            float out=0, input=0;
            if (c.mode==Wave) out=osc.tick(p,a.shape,c.phaseDegrees,c.osc,false);
            else if (env) {
                if (c.mode==Envelope || c.link!=Jack) p=float(k)/(w-1);
                out=contour.render(p,a.shape,c.curve,c.bank());
            } else if (c.mode==Random) {
                float phase=t*steps;
                int j=int(phase), n=c.loop ? c.loop : 16;
                out=randomStep(random[(j+n-1)%n],random[j%n],phase-j,a.shape);
            } else {
                // Eight-second test input with six sample gates, at unit gain
                // so the response is legible even when LEVEL is near zero.
                // Integrate the same V/ms slew limit over each display column.
                input=.84f*wave(wrapUnit(.06f+1.6f*t),1.f/3);
                if (!c.hold || !k || k*6/w!=(k-1)*6/w) held=input;
                float gain=a.level<0 ? -1.f : 1.f;
                if (c.pitch.scale) {
                    float dest=clip(5*held*gain+.1f*c.offset+transposeSteps(a.shape)/12.f,-5,5);
                    float target=example.run(dest,c.pitch)/5;
                    int glide=glideTime(a.rate);
                    float step=glide ? 1600.f/(w*glide) : 2;
                    response=k ? response+clip(target-response,-step,step) : target;
                    out=response;
                } else {
                    unsigned ms=slewMs(held>response ? a.rate : a.shape);
                    float step=ms ? 8000.f/(w*ms) : 2;
                    response=k ? response+clip(held-response,-step,step) : held;
                    out=clip(response*gain+.02f*c.offset,-1,1);
                }
            }
            if (!cv && a.level<0) out=-out;
            int pos=zero-int(out*(env ? 2*half : half));
            if (pos!=zero) rect(left+k,pos<zero?pos:zero+1,1,pos<zero?zero-pos:pos-zero,fills[c.mode]);
            if (cv && k%5<3) rect(left+k,axis-int(input*half)-1,1,2,gray);
            if (!k) previous=pos;
            int top=pos<previous ? pos : previous, bottom=pos>previous ? pos : previous;
            rect(left+k,top-1,1,bottom-top+3,color);
            previous=pos;
            if (k==cursor) dot=pos;
        }
        if (cursor>=0 && !c.muted) {
            int x=left+cursor;
            for (int k=1;k<h;k+=3) rect(x,y+k,1,1,gray);
            rect(x-3,dot-3,7,7,ink);
            rect(x-2,dot-2,5,5,white);
        }
    }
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
        const int freeSteps[]={6,17,3,14,18,5,12,2,15,9};
        int previous=0;
        for (int k=0;k<w;k++) {
            float t=float(k)/w;
            int h;
            if (mode==Random) {
                if (!index) h=freeSteps[(k*10/w)%10];
                else h=steps[(k*index/w)%7];
            }
            else if (mode==Processor) {
                if (index) {
                    // Crisp staircase sample-and-hold.
                    const int sh[]={3,13,18,7,11};
                    h=sh[(k*5/w)%5];
                } else {
                    // Smooth rising and falling slew contour.
                    h=t<.5f ? int(2+16*(2*t)*(2-2*t)) : int(18-16*(2*t-1)*(2*t-1));
                }
            }
            else if (mode==Wave) {
                float val=osc.tick(t,.33333f,0,bank,false);
                h=int(10+9*val);
            }
            else h=int(18*env.render(t,.31f,50,bank));
            h=h*11/19;
            if (!k) previous=h;
            int a=h>previous?h:previous, b=h<previous?h:previous;
            rect(x+k,y+11-a,1,a-b+2,color);
            previous=h;
        }
    }
    // Each row highlights the live selection. The filled tab is the encoder's
    // active row; the outline shows the live setting in the other row.
    void tab(int x,int y,int w,const char *label,Mode mode,int index,bool chosen,bool focus) {
        const auto color=colors[mode];
        const bool solid=chosen && focus, thumb=index>=0;
        int h=thumb ? 36 : 26;
        rect(x,y,w,h,chosen ? color : rgb(0x132229));
        if (chosen && !focus) rect(x+2,y+2,w-4,h-4,ink);
        if (thumb) icon(x+6,y+3,w-12,mode,index,solid ? ink : color);
        int n=0;
        while (label[n]) ++n;
        int step=(w<=50 && n>=4) ? 11 : 12;
        int textW=n ? (n-1)*step+10 : 0;
        text(x+(w-textW)/2,y+(thumb?19:6),label,2,solid ? ink : !thumb || chosen ? color : white,0,step);
    }
    static const char *knobHint(const Controls &c) {
        if (c.mode==Wave) return "R:SPD S:WAVE";
        if (c.mode==Envelope) return c.model() ? "R:LEN S:PEAK" : "R:ATK S:DCY";
        if (c.mode==Random) return "R:SPD S:GLID";
        if (c.mode==Ping) return "R:DIV S:PEAK";
        return c.pitch.scale ? "R:GLID S:SHFT" : "R:RISE S:FALL";
    }
    void drawPicker(const Snapshot &s, bool live=false) {
        int i=s.editor.selected;
        const Controls &c=s.controls[i];
        auto color=colors[c.mode];
        const bool top=!live && s.editor.picker.row==Picker::Modes;
        const int shape=Picker::currentShape(c);
        for (int k=0;k<ModeCount;k++)
            tab(11+k*60,13,58,modes[k],Mode(k),-1,k==c.mode,top);
        Label key,status;
        if (live) key.add("RELEASE TO EXIT");
        else if (top) key.add("PUSH:").add(Picker::rowName(c.mode)).add("  HOLD:HOME");
        else key.add("PUSH:DONE  TAP ").number(i+1).add(":MODE");
        text(12,3,key.text,1,gray);
        if (s.notice==Snapshot::NoticeUnlinked) {
            right(308,3,status.add("LINK CLEARED"),1,colors[Random]);
        } else if (c.pitch.scale) {
            right(308,3,status.add("Q ").add(noteNames[c.pitch.root]).put(' ').add(scaleNames[c.pitch.scale]),1,color);
        } else {
            right(308,3,status.add(live ? "LIVE SHAPE" : c.mode==Processor ? "LIVE  GREY INPUT" : "LIVE"),1,live ? gray : color);
        }
        Label choice,knobs;
        choice.number(i+1).put(' ').add(variation(c).text);
        text(12,44,choice.text,2,color);
        right(308,44,knobs.add(knobHint(c)),2,white);
        curve(s,i,c,62,46,false);
        center(160,113,action(c),2,white);
        const int total=Picker::options(c.mode);
        if (c.mode==Random) {
            text(3,146,"<",1,gray);
            text(311,146,">",1,gray);
            for (int k=0;k<5;k++) {
                int pos=wrap(shape+k-2,total);
                Label label;
                if (pos) label.number(pos); else label.add("FREE");
                tab(15+k*58,132,56,label.text,c.mode,pos,pos==shape,!top);
            }
        } else {
            const int step=300/total, gap=total==shapeCount ? 1 : 2, left=total==shapeCount ? 10 : 11;
            for (int k=0;k<total;k++) {
                Label label;
                if (c.mode==Processor) label.add(k ? "HOLD" : "LIVE");
                else label.add(k ? (c.mode==Wave ? oscShort : envShort)[k] : "CLS");
                tab(left+k*step,132,step-gap,label.text,c.mode,k,k==shape,!top);
            }
        }
    }
    static constexpr const char *target[] = {"RATE","SHAPE","LEVEL"};

    void drawPitch(const Snapshot &s,int i,int field) {
        auto &c=s.controls[i];
        auto q=c.pitch;
        bool setup=s.editor.menu==QuantizerMenu;
        bool bypass=setup && !q.scale;
        if (bypass) q.scale=q.savedScale;
        auto color=colors[c.mode];
        Label tag,key,detail,voltage;
        if (setup) {
            text(14,3,bypass?"OFF   EDIT SAVED SCALE":"QUANTIZER ON",1,color);
            text(208,3,"PUSH FOR MENU",1,gray);
        }
        tag.number(i+1).put(' ').add(modes[c.mode]);
        text(17,15,tag.text,3,color);
        key.add(noteNames[q.root]).put(' ').add(scaleNames[q.scale]);
        right(302,18,key,2,white);
        int note=s.notes[i];
        Label name;
        if (bypass) name.add("OFF");
        else name.pitch(q.scale?note:Quantizer::none);
        text(18,44,name.text,5,white);
        voltage.volts(s.pitchIn[i]).add(" > ");
        int mv=int(__builtin_fabsf(s.traces[i].last)*1000+.5f);
        if(s.traces[i].last<0) voltage.put('-');
        voltage.number(mv).add("mV");
        right(302,57,voltage,2,gray);
        for(int k=0;k<12;++k) {
            int x=17+k*24;
            bool hit=!bypass && q.scale && note!=Quantizer::none && chroma(note)==k;
            bool on=q.allows(k);
            rect(x,91,21,30,hit?white:on?color:rgb(0x27363c));
            char letter[]={noteNames[k][0],0};
            text(x+5,99,letter,2,on?ink:gray,14);
            if(noteNames[k][1]) rect(x+15,93,4,4,on?ink:gray);
            if(k==q.root) rect(x,125,21,3,color);
        }
        switch(field) {
        case QEnable: detail.add(q.scale ? "LEFT OFF   PUSH SCALE" : "Q OFF   PUSH/RIGHT ON");break;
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

    // Three cells mirror the actual pots. Show what SHAPE means here
    // (attack vs decay, glide or slew) and retain the other two readings.
    void parameters(const Snapshot &s,int i) {
        const auto &c=s.controls[i];
        const auto a=effective(c);
        auto color=colors[c.mode];
        Label data[3];
        const char *names[]={"RATE","SHAPE","LEVEL"};
        if (c.mode==Processor) {
            if (c.pitch.scale) {
                names[0]="GLIDE"; names[1]="SHIFT";
                data[0].number(glideTime(a.rate)).add("ms/V");
                data[1].signedNumber(transposeSteps(a.shape)).add(" ST");
            } else {
                names[0]="RISE"; names[1]="FALL";
                data[0].number(slewMs(a.rate)).add("ms");
                data[1].number(slewMs(a.shape)).add("ms");
            }
            names[2]="GAIN";
            data[2].signedNumber(int(100*a.level+(a.level<0?-.5f:.5f))).put('%');
        } else {
            if (c.mode==Envelope) {
                unsigned length=unsigned(8000*exp2f(-10*a.rate)+.5f);
                unsigned attack=unsigned(length*s.firstPeak[i]+.5f);
                names[0]=c.model()?"LENGTH":"ATTACK";
                names[1]=c.model()?"PEAK":"DECAY";
                data[0].number(c.model()?length:attack).add("ms");
                data[1].number(c.model()?attack:length-attack).add("ms");
            } else if (c.mode==Ping) {
                names[0]="CLOCK"; names[1]="PEAK";
                int slot=s.division[i]>=0 ? s.division[i] : bound(int(a.rate*pingSlots),0,pingSlots-1);
                data[0]=pace(c,slot);
                data[1].number(int(100*s.firstPeak[i]+.5f)).put('%');
            } else {
                data[0]=pace(c,s.division[i]);
                if (c.mode==Random) names[1]="GLIDE";
                data[1].number(int(100*a.shape+.5f)).put('%');
            }
            data[2].volts(a.level*(tenVolt(c.mode) || c.wideModulation()?10:5));
        }
        for (int j=0;j<3;j++) {
            int x=60+100*j;
            bool active=s.knob==j;
            rect(x-49,127,98,40,active?color:rgb(0x132229));
            center(x,131,names[j],2,active?ink:color);
            center(x,150,data[j].text,2,active?ink:white);
        }
    }

    static const char *fieldName(const Controls &c,int field) {
        switch (field) {
        case PickMode: return "MODE + SHAPE";
        case PickQuantizer: return "QUANTIZER";
        case TapTempo: return "TAP TEMPO";
        case Back: return "BACK";
        case QEnable: return "QUANTIZER";
        case QScale: return "SCALE";
        case QRoot: return "ROOT";
        case QOctave: return "OCTAVE";
        case QDegree: return "DEGREE";
        case QHysteresis: return "HYSTERESIS";
        case QDelay: return "DELAY";
        case Performance: return c.mode==Wave ? "PHASE" : c.mode==Random ? "LOOP" :
                                 c.mode==Processor ? "OFFSET" : "CURVE";
        case Variation: return "SHAPE";
        case Source: return c.mode==Processor ? "INPUT" : "CV IN";
        case Destination: return c.mode==Processor ? "CAPTURE" : "TARGET";
        case Depth: return "DEPTH";
        case Chain: return c.mode==Ping ? "START" : c.mode==Envelope ? "LINK" : "TRIG";
#ifdef RASTOUILLE_ENV10
        case OutputRange: return "RANGE";
#endif
        default: return c.mode==Ping ? "TAP TEMPO" : "HOME";
        }
    }
    static Label fieldValue(const Snapshot &s,int i,int field) {
        const auto &c=s.controls[i];
        const auto &q=c.pitch;
        Label value;
        int source=sourceFor(i,c);
        if (field==-1) {
            int amount=c.bank().value();
            if (!c.model()) return fieldValue(s,i,Performance);
            else if (isEnvelope(c.mode) && c.model()==Ratchet) value.number(repeats(amount)).add(" HITS");
            else if (c.mode==Wave && c.model()==Steps) {
                if (amount) value.number(levels(amount)).add(" LEVELS");
                else value.add("OFF");
            } else value.number(amount).put('%');
        } else switch (field) {
        case PickMode: return variation(c);
        case PickQuantizer:
            if (q.scale) value.add(noteNames[q.root]).put(' ');
            value.add(scaleNames[q.scale]);
            break;
        case TapTempo: return pace(c,s.division[i]);
        case Back: value.add(s.editor.menu==QuantizerMenu?"CHANNEL":"OVERVIEW");break;
        case QEnable: value.add(q.scale?"ON":"OFF");break;
        case QScale: value.add(scaleNames[q.scale?q.scale:q.savedScale]);break;
        case QRoot: value.add(noteNames[q.root]);break;
        case QOctave: value.signedNumber(q.octave);break;
        case QDegree: value.signedNumber(q.degree);break;
        case QHysteresis: value.number(q.hysteresis).add(" CENTS");break;
        case QDelay: value.number(q.delayMs).add("ms");break;
        case Performance:
            if (c.mode==Wave) value.number(c.phaseDegrees).add(" DEG");
            else if (c.mode==Random) value=variation(c);
            else if (c.mode==Processor) value.volts(.1f*c.offset);
            else if (!c.curve) value.add("LINEAR");
            else value.signedNumber(c.curve).put('%');
            break;
        case Variation: value.add(c.modelName());break;
        case Source: value.add(source<4?"CV ":"OUT ").number(source%4+1);break;
        case Destination: value.add(c.mode==Processor?(c.hold?"HOLD":"LIVE"):target[c.target]);break;
        case Depth: value.signedNumber(c.amount).put('%');break;
        case Chain:
            if (!isEnvelope(c.mode)) value.add(c.resetOnly?"RESET":"SYNC");
            else if (c.link==Jack) value.add(c.mode==Ping?"CYCLE":"JACK");
            else value.number(i).add(c.link==EndRise?" EOR":" EOF");
            break;
#ifdef RASTOUILLE_ENV10
        case OutputRange: value.add(c.wide?"+/-10V":"+/-5V");break;
#endif
        }
        return value;
    }

    void drawMenu(const Snapshot &s) {
        const auto &e=s.editor;
        int i=e.selected;
        const auto &c=s.controls[i];
        auto color=colors[c.mode];
        MenuItems list(e.menu,s.controls,i);
        Label title,section;
        bool toggle=list.item[e.cursor]==QEnable;
        text(10,3,toggle ? (c.pitch.scale ? "PUSH TO TURN OFF" : "PUSH TO TURN ON") :
                              "TURN TO SELECT   PUSH TO OPEN",1,gray);
        text(224,3,"HOLD EDIT HOME",1,gray);
        title.number(i+1).put(' ').add(modes[c.mode]);
        if (c.muted) title.add(" MUTE");
        text(10,15,title.text,2,color);
        right(310,15,section.add(e.menu==QuantizerMenu?"QUANTIZER":"CHANNEL MENU"),2,white);
        // The player maps its touch targets to these cells.
        for (int k=0;k<list.count;k++) {
            int f=list.item[k], x=9+152*(k%2), y=34+34*(k/2);
            bool focus=k==e.cursor;
            bool quant=f==PickQuantizer || f==QEnable;
            auto value=fieldValue(s,i,f);
            rect(x,y,149,31,focus?color:rgb(0x142229));
            const char *name=fieldName(c,f);
            int n=0;
            while (name[n]) ++n;
            if (n>11) text(x+3,y+3,name,2,focus?ink:gray,10);
            else text(x+7,y+3,name,2,focus?ink:gray,10);
            if (quant) {
                rect(x+131,y+4,10,9,focus?ink:color);
                if (!c.pitch.scale) rect(x+133,y+6,6,5,focus?color:rgb(0x142229));
            }
            auto pen=focus?ink:quant&&c.pitch.scale?color:white;
            if (value.n>12) text(x+7,y+17,value.text,1,pen,11);
            else if (value.n==12) text(x+3,y+16,value.text,2,pen,12);
            else text(x+7,y+16,value.text,2,pen,12);
        }
        // The delay tile only exists on a sampled CV input. Otherwise
        // use the spare space to show the current or saved scale.
        if (e.menu==QuantizerMenu && list.count==7) {
            auto q=c.pitch;
            if (!q.scale) q.scale=q.savedScale;
            for (int k=0;k<12;k++) {
                int x=165+12*k;
                bool hit=c.pitch.scale && s.notes[i]!=Quantizer::none && chroma(s.notes[i])==k;
                rect(x,140,9,18,hit?white:q.allows(k)?color:rgb(0x27363c));
                if (q.root==k) rect(x,161,9,3,color);
            }
        }
    }
    void setting(const Snapshot &s,int i,int field) {
        const auto &c=s.controls[i];
        auto color=colors[c.mode];
        const char *title=field<0 ? (c.model() ? c.modelName() : fieldName(c,Performance)) : fieldName(c,field);
        Label value=fieldValue(s,i,field);
        rect(11,127,298,32,color);
        text(17,132,title,3,ink);
        right(302,132,value,3,ink);
        if (s.editor.menu!=NoMenu) {
            center(160,162,"PUSH TO RETURN",1,gray);
        } else if (field>=0) {
            int count=fieldRow(c,lastField(s.controls,i))+1;
            for (int k=0;k<count;k++)
                rect(11+300*k/count,163,300/count-2,4,fieldRow(c,field)==k ? color : rgb(0x334049));
        }
    }

    void drawChannel(const Snapshot &s,int i) {
        const auto &c=s.controls[i];
        const auto &e=s.editor;
        if (e.field>=QEnable) { drawPitch(s,i,e.field); return; }
        auto color=colors[c.mode];
        Label key,hint,voltage;
        if (s.holding==i && s.holdMs>=500) {
            rect(10,1,300,11,color);
            center(160,3,"RELEASE FOR QUANTIZER",1,ink);
        } else if (s.holding==i && s.holdMs>=80) {
            rect(12,0,int(296*s.holdMs/500),2,color);
            text(12,3,"HOLD: QUANTIZER   +EDIT: MUTE",1,gray);
        } else {
            if (e.tapping) key.add("TURN TO EXIT");
            else if (e.menu!=NoMenu) key.add("PUSH FOR MENU");
            else if (e.field>=0) {
                int next=e.field+1;
                if (next==Variation && !c.hasShapes()) ++next;
                key.add("PUSH  ").add(fieldName(c,next<=lastField(s.controls,i)?next:-1));
            } else if (s.pinned) key.add("PUSH:MENU  TAP ").number(i+1).add(":MODE");
            else key.add("TAP ").number(i+1).add(" TO FOCUS");
            text(12,3,key.text,1,gray);
            if (c.pitch.scale) hint.add("Q ").add(noteNames[c.pitch.root]).put(' ').add(scaleNames[c.pitch.scale]);
            else if (c.mode==Processor) hint.add("GREY INPUT");
            else if (c.mode==Random) hint.add("EXAMPLE");
            else if (e.field>=0 || s.pinned) hint.add("HOLD EDIT HOME");
            right(308,3,hint,1,c.pitch.scale ? color : gray);
        }

        rect(11,14,22,21,color);
        char id[]={char('1'+i),0};
        text(17,18,id,2,ink);
        text(41,17,modes[c.mode],2,color);
        Label shape=variation(c);
        text(41+12*(c.mode==Ping?5:c.mode==Envelope || c.mode==Processor?3:4),17,shape.text,2,white);
        if (c.muted) voltage.add("MUTE");
        else if (c.pitch.scale) voltage.pitch(s.notes[i]).put(' ').volts(s.traces[i].last);
        else voltage.volts(s.traces[i].last);
        right(308,17,voltage,2,c.muted ? colors[Envelope] : white);
        bool pair=c.mode==Ping && i<3 && s.controls[i+1].link!=Jack &&
                  (s.knob==Rate || s.knob==Shape) && e.field<0;
        if (pair) {
            for (int j=0;j<2;j++) {
                int y=53+31*j;
                uint16_t tint=colors[s.controls[i+j].mode];
                char n[]={char('1'+i+j),0};
                text(20,y-7,n,2,tint);
                graph(i+j,40,y,2,12,tint);
            }
        } else curve(s,i,c,40,58,false);

        Label detail;
        uint16_t detailColor=white;
        if (e.tapping) {
            if (s.pingInterval[i]) {
                unsigned bpm=(60*sampleRate+s.pingInterval[i]/2)/s.pingInterval[i];
                detail.number(bpm).add(" BPM  ").number((s.pingInterval[i]+4)/8).add("ms");
                detailColor=color;
            } else if (s.pingArmed[i]) {
                detail.add("TAP 1/2   TAP AGAIN");
                detailColor=color;
            } else detail.add("TAP EDIT   TURN TO EXIT");
        } else if (s.notice==Snapshot::NoticeRouted) {
            int source=sourceFor(i,c);
            if (c.mode==Processor) detail.add("INPUT  CV ").number(source+1);
            else detail.add("CV").number(source+1).add(" > ").add(target[c.target]).put(' ').signedNumber(c.amount).put('%');
            detailColor=color;
        } else if (s.notice==Snapshot::NoticeLinked) {
            detail.add(c.mode==Ping ? "START  " : "LINK  ");
            if (c.link==Jack) detail.add(c.mode==Ping ? "CYCLE" : "JACK");
            else detail.number(i).add(c.link==EndRise ? " EOR" : " EOF");
            detailColor=color;
        } else if (pair) detail.add("PEAK ").number(int(s.firstPeak[i]*100+.5f)).add("%   ")
                             .number(int(s.firstPeak[i]*s.duration[i]/8+.5f)).add("ms");
        else if ((e.field>=Source && e.field<=Depth) || (s.knob>=0 && s.knob<=2)) {
            int source=sourceFor(i,c);
            detail.add(source<4?"CV":"OUT").number(source%4+1).put(' ').volts(c.cv).add(" > ");
            if (c.mode==Processor) detail.add(c.hold?"HOLD":"LIVE");
            else detail.add(target[c.target]).put(' ').signedNumber(c.amount).put('%');
        } else if (c.mode==Ping) {
            if (!s.duration[i]) detail.add("WAITING FOR TWO CLOCKS");
            else detail.add(c.link==Jack?"CYCLE ":"SHOT ").number((s.duration[i]+4)/8).add("ms");
        } else detail.add(action(c));
        center(160,105,detail.text,2,detailColor);
        if (e.field>=0 || s.knob==-2) setting(s,i,e.field);
        else parameters(s,i);
    }
    void draw(const Snapshot &s) {
        rect(0,0,width,height,ink);
        if (s.editor.browsing()) { drawMenu(s); return; }
        if (s.editor.picker.row) { drawPicker(s); return; }
        if (s.focus>=0 && s.knob==Snapshot::LiveShape) { drawPicker(s,true); return; }
        if (s.editor.tapping || s.editor.field>=0) { drawChannel(s,s.editor.selected); return; }
        if (s.focus < 0) {
            for (int i=0; i<4; ++i) {
                int y = 43*i;
                auto &c = s.controls[i];
                auto color = colors[c.mode];
                char id[] = {char('1'+i),0};
                if (i) rect(14,y,292,1,rgb(0x26373e));
                rect(18,y+8,25,28,flash[i]?white:color);
                text(23,y+11,id,3,ink);
                if (i==s.editor.selected) {
                    rect(2,y+6,3,31,color);
                    for (int k=0;k<6;++k) rect(8+k,y+15+k,1,13-2*k,white);
                }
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
                graph(i,117,y+21,1,15,color,tenVolt(c.mode) ? y+36 : y+21);
                auto time = c.pitch.scale ? Label{}.pitch(s.notes[i]) : pace(c,s.division[i]);
                int size = time.n>3 ? 2 : 3;
                text(301-(time.n*6-1)*size,y+11,time.text,size,white,21);
            }
            return;
        }
        drawChannel(s,s.focus);
    }
};
}
