// LCD bring-up for Tapage M2. No live trigger generation. GP17 stays low.
#include "display.h"
#include "pico/stdlib.h"
#include "hardware/spi.h"
#include <initializer_list>
#include <cstring>

namespace {
constexpr int SCK=6, MOSI=7, DC=8, CS=9, RST=10, ARM=17;
constexpr int X_OFFSET=1, Y_OFFSET=2;
constexpr uint8_t LANDSCAPE=0xa0; // MY | MV, flex on the right, RGB
void output(int n,bool level) {
    gpio_init(n); gpio_put(n,level); gpio_set_dir(n,GPIO_OUT);
}
void cmd(uint8_t command,std::initializer_list<uint8_t> data={}) {
    gpio_put(CS,0); gpio_put(DC,0);
    spi_write_blocking(spi0,&command,1);
    gpio_put(DC,1);
    if(data.size())spi_write_blocking(spi0,data.begin(),data.size());
    gpio_put(CS,1);
}
void init() {
    output(ARM,false);
    for(int pin:{14,15,16,18,19,21,22})output(pin,false);
    output(CS,true); output(DC,true); output(RST,false);
    spi_init(spi0,4000000);
    gpio_set_function(SCK,GPIO_FUNC_SPI);gpio_set_function(MOSI,GPIO_FUNC_SPI);
    sleep_ms(20);gpio_put(RST,true);sleep_ms(150);
    // ER-TFT018-3 controller settings. See the vendor reference linked in README.
    cmd(0x11);sleep_ms(150);
    cmd(0xb1,{5,60,60});cmd(0xb2,{5,60,60});cmd(0xb3,{5,60,60,5,60,60});
    cmd(0xb4,{3});
    cmd(0xc0,{0x28,8,4});cmd(0xc1,{0xc0});cmd(0xc2,{0x0d,0});
    cmd(0xc3,{0x8d,0x2a});cmd(0xc4,{0x8d,0xee});cmd(0xc5,{5});
    cmd(0x36,{LANDSCAPE});
    cmd(0xe0,{4,34,7,10,46,48,37,42,40,38,46,58,0,1,3,19});
    cmd(0xe1,{4,22,6,13,45,38,35,39,39,37,45,59,0,1,4,19});
    cmd(0x3a,{5}); // RGB565
}
uint16_t previous[W*H];
uint8_t row[2*W];
// Send one bounding window in display byte order. The first update includes all pixels.
void present(bool first) {
    if(render())panic("LCD view");
    int left=W,top=H,right=-1,bottom=-1;
    auto frame=pixels();
    for(int y=0;y<H;++y)for(int x=0;x<W;++x){
        int i=y*W+x;
        if(!first && previous[i]==frame[i])continue;
        if(x<left)left=x;
        if(x>right)right=x;
        if(y<top)top=y;
        bottom=y;
    }
    if(right<left)return;
    cmd(0x2a,{0,uint8_t(left+X_OFFSET),0,uint8_t(right+X_OFFSET)});
    cmd(0x2b,{0,uint8_t(top+Y_OFFSET),0,uint8_t(bottom+Y_OFFSET)});
    cmd(0x2c);
    gpio_put(CS,0);
    for(int y=top;y<=bottom;++y){
        for(int x=left;x<=right;++x) {
            uint16_t c=previous[y*W+x]=frame[y*W+x];
            row[2*(x-left)]=uint8_t(c>>8);
            row[2*(x-left)+1]=uint8_t(c);
        }
        spi_write_blocking(spi0,row,2*(right-left+1));
    }
    gpio_put(CS,1);
}
// Repeatable bench scenes. The second matches the browser's exported LCD.
const View scenes[]={
    {1,1,1,8,0,0,"8 BARS","PTN 02 IN 8 BARS","@ INT ~ BPM","128.0","NEXT BAR","STEP","A*1 B*2 C*4 D*24 E*3 F/2"},
    {3,7,2,8,96,1,"","","","128.0","CH B","5:4 > *2","ARMED *2 ~ PTN IN 2 BARS",
     Channels,1,4,{},0,6,{"*1","5:4","*4","*24","*3","/2"}},
    {3,8,4,8,240,1,"8 BARS","PTN 04 IN 1 BEAT","@ INT ~ BPM","128.0","PTN ~ 4B RAMP","> 136.0","OUT B 5:4 > *2 ~ PTN IN 1 BEAT"},
    {4,2,1,8,0,0,"8 BARS","PTN 05 IN 7 BARS","@ INT ~ BPM","130.0","RAMP ~ 3 BARS","> 136.0","PUSH TO HOLD"},
    {99,32,4,32,238,1,"32 BARS > 16","PTN 01 IN 1 BEAT","@ INT ~ BPM","240.0","BEAT ~ 16B RAMP","> 140.0","OUT A /16 > *24 ~ PTN IN 1 BEAT +5"},
    {2,3,7,9,175,0,"","","","128.0","CH H","/8 > *2","ARMED *2 ~ PTN IN 7 BARS",
     Channels,1,7,{},6,2,{"/4","/8","/16","3:2","5:4","7:4"}},
    {2,3,7,9,175,0,"","","","128.0","CH A","5:4","LIVE *1 ~ NEXT BAR",
     Ratio,0,7,{},0,0,{"*1","*2","*4","*24","*3","/2"}},
    {4,9,16,9,255,0,"","","","128.0","NEXT PTN","","",Config,0,16,{16,32,99}}
};
}
int main(){
    init();
    bool first=true;
    for(;;)for(const auto &scene:scenes){
        *view()=scene;
        present(first);
        if(first){cmd(0x29);first=false;}
        sleep_ms(3500);
    }
}
