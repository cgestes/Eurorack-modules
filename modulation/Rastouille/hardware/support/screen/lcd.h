#pragma once
#include <atomic>
#include "hardware/spi.h"
#include "pico/multicore.h"
#include "screen.h"

namespace lcd {
using namespace rastouille;
// S5, Waveshare 22224. SPI1 is owned entirely by core 1.
constexpr unsigned dc = 8, cs = 9, sck = 10, tx = 11, rst = 28;
static Screen screen;
static Snapshot fifo[8];
static std::atomic<unsigned> head{0}, tail{0};
static volatile unsigned dropped;

inline void publish(const Snapshot &s) {
    unsigned at = head.load(std::memory_order_relaxed);
    unsigned next = (at+1)%8;
    if (next == tail.load(std::memory_order_acquire)) { ++dropped; return; }
    fifo[at] = s;
    head.store(next,std::memory_order_release);
}
inline bool consume(Snapshot &s) {
    unsigned at = tail.load(std::memory_order_relaxed);
    if (at == head.load(std::memory_order_acquire)) return false;
    s = fifo[at];
    tail.store((at+1)%8,std::memory_order_release);
    return true;
}
inline void command(uint8_t op, const uint8_t *args=nullptr, unsigned n=0) {
    gpio_put(cs,false);
    gpio_put(dc,false);
    spi_write_blocking(spi1,&op,1);
    gpio_put(dc,true);
    if (n) spi_write_blocking(spi1,args,n);
    gpio_put(cs,true);
}
inline void init() {
    constexpr unsigned pins[] = {dc,cs,rst};
    for (auto pin : pins) {
        gpio_init(pin);
        gpio_put(pin,true);
        gpio_set_dir(pin,GPIO_OUT);
    }
    spi_init(spi1,25000000);
    spi_set_format(spi1,8,SPI_CPOL_0,SPI_CPHA_0,SPI_MSB_FIRST);
    gpio_set_function(sck,GPIO_FUNC_SPI);
    gpio_set_function(tx,GPIO_FUNC_SPI);
    gpio_put(rst,false);
    sleep_ms(20);
    gpio_put(rst,true);
    sleep_ms(120);
    command(0x11); // Sleep out
    sleep_ms(120);
    const uint8_t orientation = 0x70, format = 0x55;
    command(0x36,&orientation,1); // landscape, RGB
    command(0x3a,&format,1);      // 16-bit pixel data
    command(0x21);               // IPS inversion
    command(0x13);
}
inline void send() {
    // The visible rows occupy 34..205 of ST7789V3 RAM in landscape.
    const uint8_t x[] = {0,0,1,63}, y[] = {0,34,0,205};
    command(0x2a,x,4);
    command(0x2b,y,4);
    command(0x2c);
    spi_set_format(spi1,16,SPI_CPOL_0,SPI_CPHA_0,SPI_MSB_FIRST);
    gpio_put(cs,false);
    spi_write16_blocking(spi1,screen.pixels,width*height);
    gpio_put(cs,true);
    spi_set_format(spi1,8,SPI_CPOL_0,SPI_CPHA_0,SPI_MSB_FIRST);
}
inline void task() {
    init();
    bool first = true;
    Snapshot s;
    while (true) {
        uint32_t start = time_us_32();
        bool changed = false;
        while (consume(s)) {
            screen.push(s);
            changed = true;
        }
        if (changed) {
            screen.draw(s);
            send();
            if (first) { command(0x29); first = false; }
        }
        int32_t left = 50000-int32_t(time_us_32()-start);
        if (left > 0) sleep_us(left);  // target 20 fps
    }
}
}
