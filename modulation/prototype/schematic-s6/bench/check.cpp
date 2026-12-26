#include "patch.h"
#include <cassert>
#include <cstdio>
#include <vector>
#include <utility>
using namespace s6;

struct Fixture {
    std::vector<std::pair<unsigned,unsigned>> writes,frames;
    uint16_t registers[32]{};
    unsigned fault=0, enabled=0;
    void dac(unsigned reg,uint16_t value) {
        assert(reg<32);
        writes.emplace_back(reg,value);
        registers[reg]=value;
        if(reg==9 && !(value&15)) ++enabled;
    }
    uint16_t read(unsigned reg) const {
        if(reg==1) return fault==1 || (fault==5 && enabled) ? 0x0920 : 0x0a61;
        if(reg==2 && fault==6) return 1;
        if(reg==6 && fault==2) return 0;
        return registers[reg];
    }
    uint16_t adc(uint16_t command,unsigned bytes) {
        frames.emplace_back(command,bytes);
        if(fault==3 || (fault==4 && (command>>8)==0x0d)) return 0;
        return command&255;
    }
    void delay(unsigned) {}
};

static void testPatch() {
    for(int k=0;k<8;++k) {
        for(int d=-55;d<=55;d++) assert(decode(centers[k]+d)==k);
        assert(decode(centers[k]+56)==-1 && decode(centers[k]-56)==-1);
    }
    assert(decode(0)==-1 && decode(4095)==-1);
    for(unsigned plugs=0;plugs<256;plugs++) for(unsigned keys=0;keys<16;keys++) {
        Patch p;
        for(unsigned i=0;i<4;i++) {
            int k=((plugs>>(4+i))&1) | (((plugs>>i)&1)<<1) | (((keys>>i)&1)<<2);
            for(unsigned ms=0;ms<15;ms++) p.row[i].scan(centers[k]);
            assert(p.row[i].key.on()==bool(keys&(1u<<i)));
        }
        assert(p.canArm()==!keys);
        for(unsigned t=0;t<8;t++) p.tick(t,0,t&3,zero(t&3));
        Indicators diag;
        diag.read(p);
        assert(diag.mask==plugs && diag.known==255 && !diag.clocks && !diag.bad);
        assert(!p.physical && !p.routed);
        for(unsigned i=0;i<4;i++) {
            int prev=int(i);
            while(prev>=0 && !(plugs&(1u<<prev))) --prev;
            assert(p.source[i]==(prev<0?8u:unsigned(prev)));
        }
        for(unsigned g=0;g<4;g++) {
            p.clearFlashes();
            p.tick(8+g*2,1<<g,0,zero(0));
            unsigned expected=0;
            if(plugs&(1u<<g)) for(unsigned k=g;k<4;k++) {
                if(k!=g && (plugs&(1u<<k))) break;
                expected|=1u<<k;
            }
            assert(p.routed==expected);
            p.tick(9+g*2,0,0,zero(0));
        }
    }
    Patch p;
    for(auto &r:p.row) for(int n=0;n<15;n++)r.scan(centers[0]);
    for(int n=0;n<14;n++) p.row[2].scan(centers[2]);
    assert(!p.row[2].gate.stable() && !p.canArm());
    p.row[2].scan(0);
    assert(!p.row[2].key.on() && !p.canArm());
    // Single out-of-window glitch (e.g. key bounce) must not drop committed plug state.
    Patch bounce;
    for(auto &r:bounce.row) for(int n=0;n<15;n++) r.scan(centers[2]); // TRIG plugged
    bounce.tick(0,1,0,zero(0));
    bounce.tick(1,0,0,zero(0));
    bounce.tick(2,1,0,zero(0));
    assert(bounce.routed==1);
    bounce.row[0].scan(2500); // mid-bounce invalid code
    assert(bounce.row[0].gate.on() && !bounce.row[0].key.on());
    for(int n=0;n<14;n++) bounce.row[0].scan(0); // 15 consecutive invalid samples finally drop plugs
    assert(!bounce.row[0].gate.on() && !bounce.row[0].cv.on());
    for(int n=0;n<15;n++) p.row[2].scan(centers[2]);
    p.tick(0,4,0,0);
    assert(!p.routed); // Already high when inserted.
    p.tick(1,0,0,0);
    p.tick(2,4,0,0);
    assert(p.routed==12 && p.width[2]==160);
    for(int n=3;n<162;n++) p.tick(n,4,0,0);
    assert(p.width[2]==1);
    p.tick(162,4,0,0);
    assert(!p.width[2]);
    for(unsigned i=0;i<4;i++) {
        assert(sample(i,ClockTest,0,true,true)==(positive(i)?32768:65535));
        assert(sample(i,ClockTest,0,true,false)==zero(i));
        assert(sample(i,ClockTest,0,false,true)==zero(i));
    }
    // A CV pulse train reaches 1/2. Grounded TRIG 3 shields 3/4.
    for(unsigned j=0;j<4;j++) {
        Patch q;
        for(unsigned i=0;i<4;i++) for(unsigned n=0;n<15;n++)
            q.row[i].scan(centers[(i==j?1:0)+(i==2?2:0)]);
        for(unsigned t=0;t<48004;t++) {
            unsigned i=t&3;
            q.tick(t,0,i,zero(i)+(i==j && t>=16000 && t%16000<100?31000:0));
            if(t<48000+j)assert(q.automatic==8 && !q.routed);
        }
        assert(q.automatic==4+j && q.routed==3 && q.source[3]==2);
        // No retrigger between thresholds and on a held high.
        q.clearFlashes();
        q.tick(48004+j,0,j,zero(j)+10000);
        q.tick(48008+j,0,j,zero(j)+16000);
        assert(!q.routed);
        q.tick(88004+j,0,j,zero(j));
        assert(q.automatic==8 && q.source[0]==8);
    }
    Tracker c;
    unsigned now=0xfffff000u;
    for(unsigned j=0;j<3;j++) {
        c.observe(true,false,now); c.observe(true,true,now+1);
        now+=8000;
    }
    assert(c.locked && c.period==8000);
    c.observe(true,false,now); c.observe(true,true,now+1000);
    assert(!c.locked);
    c.observe(false,false,now+2000);
    assert(!c.first && !c.locked);
    puts("PASS all 256 jack masks x 16 key chords, 0 V, invalid, bounce, hot high, trigger splits, CV clocks, hysteresis, wrap, timeouts, pulses");
}

int main() {
    testPatch();
    for(unsigned mask=0;mask<16;mask++)
        for(unsigned i=0;i<4;i++)
            assert(((ranges(mask)>>(4*i))&15)==((mask&(1u<<i))?1:5));
    for(unsigned i=0;i<4;i++) {
        assert(sample(i,Low,0,true)==0 && sample(i,Mid,0,true)==32768);
        assert(sample(i,High,0,true)==65535);
        assert(milliVolts(i,zero(i))==0);
        const int base=positive(i)?0:32768;
        for(int code=0;code<=65535;code++) {
            int16_t wave=code-32768;
            assert(sample(i,Sine110,wave,true)==code && sample(i,Sine1024,wave,true)==code);
            for (int test=0;test<Tests;test++) assert(sample(i,Test(test),wave,false)==base);
            assert(milliVolts(i,code)==int((code-base)*0.15625*1.00442));
            if(code) assert(milliVolts(i,code)>=milliVolts(i,code-1));
        }
    }
    Fixture ok;
    assert(start(ok) && ok.enabled==1);
    using Sequence=std::vector<std::pair<unsigned,unsigned>>;
    Sequence w={{9,65535},{3,0x0a84},{4,0},{6,15},{10,ranges(positiveMask)}};
    Sequence a={{0x8500,4},{0x030f,3}};
    for(unsigned i=0;i<4;i++) {
        w.emplace_back(16+i,positive(i)?0:32768);
        a.emplace_back(0x0b00+i*512+(positive(i)?5:1),3);
    }
    w.emplace_back(14,0x10);w.emplace_back(9,0xfff0);
    a.emplace_back(0xa000,4);
    assert(w==ok.writes && a==ok.frames);
    for(unsigned fault=1;fault<=6;fault++) {
        Fixture bad;
        bad.fault=fault;
        assert(!start(bad) && bad.registers[9]==0xffff);
        assert(bad.enabled==(fault==5?1u:0u));
    }
    ArmSwitch arm;
    for(int i=0;i<1000;i++) assert(!arm.update(true,false));
    arm.update(false,false);
    for(int i=0;i<1000;i++) assert(!arm.update(true,i==50));
    arm.update(false,false);
    for(int i=0;i<799;i++) assert(!arm.update(true,false));
    for(int i=0;i<1000;i++) assert(arm.update(true,false));
    arm.update(false,true);
    for(int i=0;i<799;i++) assert(arm.update(true,true));
    assert(!arm.update(true,true));
    puts("PASS 16 range masks, 4 x 65536 codes, boot sequence, 6 injected errors, hold and release");
}
