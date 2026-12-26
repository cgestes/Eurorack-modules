#pragma once
#include <stdint.h>

namespace s6 {
constexpr unsigned positiveMask=0x5;  // A and C positive, B and D bipolar
constexpr bool positive(unsigned i) { return (positiveMask>>i)&1; }
constexpr uint16_t ranges(unsigned mask) {
    uint16_t word=0;
    for (unsigned i=0;i<4;i++) word |= (((mask>>i)&1)?1u:5u)<<(4*i);
    return word;
}
constexpr uint8_t inputRange(unsigned i) { return positive(i)?5:1; }
constexpr uint16_t zero(unsigned i) { return positive(i)?0:32768; }
constexpr uint16_t adcWrite(uint8_t reg,uint8_t v) { return (reg<<9)|0x100|v; }
constexpr int milliVolts(unsigned i,uint16_t raw) {
    // ADS8684A straight binary. Undo nominal DC loss to a 1 Mohm input.
    int n=int(raw)-zero(i);
    return int((int64_t(n)*10240*1004420)/(65536LL*1000000));
}
enum Test {Low,Mid,High,Sine110,Sine1024,ClockTest,Tests};
inline uint16_t sample(unsigned i,Test test,int16_t sine,bool held,bool pulse=false) {
    if (!held) return zero(i);
    if (test==ClockTest) return pulse ? (positive(i)?32768:65535) : zero(i);
    if (test==Low) return 0;
    if (test==Mid) return 32768;
    if (test==High) return 65535;
    return uint16_t(32768+int(sine));
}

// Called at 1 kHz. Require an initial release and a fresh hold after each toggle.
struct ArmSwitch {
    unsigned ms=0;
    bool latched=true, armed=false;
    bool update(bool editDown,bool anyKeyDown) {
        if (!editDown) {ms=0;latched=false;}
        else if (!latched) {
            if (!armed && anyKeyDown) {ms=0;latched=true;}
            else if (++ms==800) {armed=!armed;latched=true;}
        }
        return armed;
    }
};

// Transport offers dac(reg,value), read(reg), adc(command,frameBytes), delay(ms).
// Never unmute on a bad echo. DACRANGE is write-only. Verify it electrically.
template<class IO> bool start(IO &io) {
    io.dac(9,0xffff);
    if ((io.read(1)&0xfffc)!=0x0a60) return false;
    io.dac(3,0x0a84);    // reserved bits preserved, DEV-PWDWN cleared
    io.dac(4,0);         // internal reference on
    io.dac(6,0xf);       // all four synchronous
    io.dac(10,ranges(positiveMask));
    io.adc(0x8500,4);    // program register reset
    io.delay(30);
    if ((io.read(2)&7) || (io.read(9)&15)!=15 || (io.read(6)&15)!=15 ||
        (io.read(3)&0x20) || (io.read(4)&0x4000)) return false;
    if ((io.adc(adcWrite(1,15),3)&15)!=15) return false;
    for (unsigned i=0;i<4;++i) {
        auto r=inputRange(i);
        if ((io.adc(adcWrite(5+i,r),3)&15)!=r) return false;
        io.dac(16+i,zero(i));
    }
    io.dac(14,0x10);      // SOFT-LDAC
    io.delay(1);
    if (io.read(2)&7) return false;
    io.adc(0xa000,4);     // discard command frame, channel 0 comes next
    io.dac(9,0xfff0);
    if ((io.read(9)&15)!=0 || (io.read(1)&0xfffc)!=0x0a60) {
        io.dac(9,0xffff);
        return false;
    }
    return true;
}
}
