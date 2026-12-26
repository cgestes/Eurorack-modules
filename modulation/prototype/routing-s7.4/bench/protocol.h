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
    // At nominal 1 MΩ, Iin = (Vpin - 2.25 V)/1 MΩ. U15 isolates the Panel RC on CV1–4.
    // 20.48 V / 65536 = 5/16 mV per count. No measured trims in this bench image.
    const int r=(channel==4 || channel==5) ? 4420 : 2210;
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

// Startup for DAC81404 + 8-channel ADS8688A (CV1-6, CLK, RST).
template<class IO> bool start(IO &io) {
    io.dac(9,0xffff);
    if ((io.read(1)&0xfffc)!=0x0a60) return false;
    io.dac(3,0x0a84);    // DEV-PWDWN cleared, SDO-EN kept
    io.dac(4,0);         // internal reference on
    io.dac(6,0xf);       // all four channels synchronous
    io.dac(10,ranges(positiveMask));
    io.adc(0x8500,4);    // ADS8688A program register reset
    io.delay(30);
    if ((io.read(2)&7) || (io.read(9)&15)!=15 || (io.read(6)&15)!=15 ||
        (io.read(3)&0x20) || (io.read(4)&0x4000)) return false;
    // Enable channels 0..7 (0xff) in AUTO_SEQ_EN (reg 0x01).
    if ((io.adc(adcWrite(1,0xff),3)&0xff)!=0xff) return false;
    for (unsigned i=0;i<adcChannels;++i) {
        auto r=inputRange(i);
        if ((io.adc(adcWrite(5+i,r),3)&15)!=r) return false;
    }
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
}
