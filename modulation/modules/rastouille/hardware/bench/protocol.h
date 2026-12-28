#pragma once
#include <stdint.h>

namespace s7 {
constexpr unsigned positiveMask=0x5; // OUT1 & OUT3 0..10 V; OUT2 & OUT4 +/-5 V
constexpr unsigned adcChannels=8;    // AIN0..3 = CV1..4, AIN4 = CLK, AIN5 = RST, AIN6..7 = X CV5..6
constexpr bool positive(unsigned i) { return i<4 && ((positiveMask>>i)&1); }
constexpr uint16_t ranges(unsigned mask) {
    uint16_t word=0;
    for (unsigned i=0;i<4;i++) word |= (((mask>>i)&1)?1u:5u)<<(4*i);
    return word;
}
// ADS8688A code 0 = ±2.5 × 4.096 V for every CV, CLK and RST input.
// Output zero depends only on the DAC range. The ADC always uses offset binary.
constexpr uint8_t inputRange(unsigned) { return 0; }
constexpr uint16_t zero(unsigned i) { return positive(i)?0:32768; }
constexpr uint16_t adcWrite(uint8_t reg,uint8_t v) { return (reg<<9)|0x100|v; }
constexpr int milliVolts(unsigned channel, uint16_t raw) {
    // At nominal 1 MΩ, Iin = (Vpin - 2.25 V)/1 MΩ. U15/16 isolate every first RC stage.
    // 20.48 V / 65536 = 5/16 mV per count. No measured trims in this bench image.
    constexpr int r=2210;
    const int64_t mv16 = int64_t(int(raw)-32768)*5*(1000000+r) - 16LL*2250*r;
    // X places the first series resistor BEFORE its 2.2 MΩ return.
    const int64_t corrected=channel>=6 ? mv16*2202210/2200000 : mv16;
    return int((corrected + (corrected>=0 ? 8000000 : -8000000))/16000000);
}
// 74HC595 byte: QA..QD (bits 0..3) = LED1..4, QE..QH (bits 4..7) = EOR1..4.
constexpr uint8_t shiftByte(unsigned ledMask,unsigned eorMask) {
    return uint8_t((ledMask&0xfu) | ((eorMask&0xfu)<<4));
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

// Keep the synth, calibration and joystick in the original 10 V code domain.
// The S7.7 network gives 65/3 V per 65536 DAC steps. Round once, symmetrically.
constexpr uint16_t centeredCode(uint16_t code, bool unipolar) {
    // A clipped positive command is the full-scale test point (+5 or +10 V).
    if (code==65535) return unipolar ? 63015 : 47892;
    const int v = int(code) - (unipolar ? 0 : 32768);
    return uint16_t(32768 + (6*v + (v<0 ? -6 : 6))/13);
}

template<class IO> void stageOutput(IO &io, unsigned i, uint16_t value, bool unipolar=false) {
#ifdef RASTOUILLE_ECO
    io.dac(8+i, centeredCode(value, unipolar));
#else
    (void)unipolar;
    io.dac(16+i, value);
#endif
}
template<class IO> void latchOutputs(IO &io) {
#ifdef RASTOUILLE_ECO
    io.dac(5,0x10);
#else
    io.dac(14,0x10);
#endif
}

template<class IO> bool setupADC(IO &io) {
    if ((io.adc(adcWrite(1,0xff),3)&0xff)!=0xff) return false;
    for (unsigned i=0;i<adcChannels;++i) {
        auto r=inputRange(i);
        if ((io.adc(adcWrite(5+i,r),3)&15)!=r) return false;
    }
    return true;
}

#ifdef RASTOUILLE_ECO
// TI SBAS871C tables 8-17. Check type, channel count and RSTSEL, ignore
// VERSIONID. PWDWN would ground the DAC and drive the jack negative.
template<class IO> bool start(IO &io) {
    constexpr uint16_t id = 0x0494;
    if ((io.read(1)&0xfffc)!=id) return false;
    io.dac(5,0x000a);  // software reset to pin-strapped midscale
    io.adc(0x8500,4);
    io.delay(30);
    if ((io.read(1)&0xfffc)!=id || io.read(3)!=0 || io.read(4)!=0 ||
        (io.read(7)&1)) return false;
    for (unsigned i=0;i<4;i++)
        if (io.read(8+i)!=32768) return false;
    // SYNC resets to FF00. Preserve factory bits, disable broadcast and
    // arm all four synchronous writes before the first channel update.
    const uint16_t sync=io.read(2);
    if ((sync&0x0f0f)!=0x0f00) return false;
    io.dac(2,(sync&0xf0f0)|0x000f);
    if ((io.read(2)&0x0f0f)!=0x000f || !setupADC(io)) return false;
    for (unsigned i=0;i<4;i++) stageOutput(io,i,32768);
    latchOutputs(io);
    io.delay(1);
    if ((io.read(1)&0xfffc)!=id || (io.read(7)&1)) return false;
    io.adc(0xa000,4);
    return true;
}
#else
// Startup for DAC81404 + 8-channel ADS8688A (CV1-6, CLK, RST).
template<class IO> bool start(IO &io) {
    // Register 9 is live DAC1 data on the S7.7 converter.
    if ((io.read(1)&0xfffc)!=0x0a60) return false;
    io.dac(9,0xffff);
    io.dac(3,0x0a84);    // DEV-PWDWN cleared, SDO-EN kept
    io.dac(4,0);         // internal reference on
    io.dac(6,0xf);       // all four channels synchronous
    io.dac(10,ranges(positiveMask));
    io.adc(0x8500,4);    // ADS8688A program register reset
    io.delay(30);
    if ((io.read(2)&7) || (io.read(9)&15)!=15 || (io.read(6)&15)!=15 ||
        (io.read(3)&0x20) || (io.read(4)&0x4000)) return false;
    if (!setupADC(io)) return false;
    for (unsigned i=0;i<4;++i) io.dac(16+i,zero(i));
    io.dac(14,0x10);     // SOFT-LDAC
    io.delay(1);
    if (io.read(2)&7) return false;
    io.adc(0xa000,4);    // AUTO_RST: prime scan so next frame returns AIN0
    io.dac(9,0xfff0);    // unmute OUT1..4
    if ((io.read(9)&15)!=0 || (io.read(1)&0xfffc)!=0x0a60) {
        io.dac(9,0xffff);
        return false;
    }
    return true;
}
#endif
}
