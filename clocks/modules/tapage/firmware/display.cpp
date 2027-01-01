#include "display.h"
namespace {
View state;
uint16_t fb[W*H];
int faults;
constexpr uint16_t rgb(int r,int g,int b){return ((r>>3)<<11)|((g>>2)<<5)|(b>>3);}
constexpr uint16_t ink=rgb(6,9,10), paper=rgb(248,246,232), gold=rgb(248,194,88),
    played=rgb(172,131,69),rule=rgb(55,60,60), muted=rgb(189,194,189), dark=rgb(38,42,41);
void box(int x,int y,int w,int h,uint16_t c) {
    if(x<0||y<0||x+w>W||y+h>H||w<0||h<0){faults|=1;return;}
    for(int j=y;j<y+h;++j) for(int i=x;i<x+w;++i)fb[j*W+i]=c;
}
// 5 by 7 bitmap alphabet. One mask per row, MSB at left. No OS font lookup.
constexpr char alphabet[]="0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ .*:/+->~@#=%|";
constexpr uint8_t font[][7]={
 {14,17,19,21,25,17,14},{4,12,4,4,4,4,14},{14,17,1,2,4,8,31},{30,1,1,14,1,1,30},
 {2,6,10,18,31,2,2},{31,16,30,1,1,17,14},{6,8,16,30,17,17,14},{31,1,2,4,8,8,8},
 {14,17,17,14,17,17,14},{14,17,17,15,1,2,12},
 {14,17,17,31,17,17,17},{30,17,17,30,17,17,30},{15,16,16,16,16,16,15},
 {30,17,17,17,17,17,30},{31,16,16,30,16,16,31},{31,16,16,30,16,16,16},
 {15,16,16,19,17,17,15},{17,17,17,31,17,17,17},{14,4,4,4,4,4,14},
 {7,2,2,2,2,18,12},{17,18,20,24,20,18,17},{16,16,16,16,16,16,31},
 {17,27,21,21,17,17,17},{17,25,25,21,19,19,17},{14,17,17,17,17,17,14},
 {30,17,17,30,16,16,16},{14,17,17,17,21,18,13},{30,17,17,30,20,18,17},
 {15,16,16,14,1,1,30},{31,4,4,4,4,4,4},{17,17,17,17,17,17,14},
 {17,17,17,17,17,10,4},{17,17,17,21,21,27,17},{17,17,10,4,10,17,17},
 {17,17,10,4,4,4,4},{31,1,2,4,8,16,31},
 {0,0,0,0,0,0,0},{0,0,0,0,0,4,4},{0,17,10,4,10,17,0},{0,4,4,0,4,4,0},
 {0,4,0,31,0,4,0},{0,4,4,31,4,4,0},{0,0,0,31,0,0,0},{0,4,2,31,2,4,0},
 {0,0,0,4,0,0,0},{16,24,28,31,28,24,16},{0,31,31,31,31,31,0},
 {4,4,31,4,4,0,31},{17,17,2,4,8,17,17},{1,1,2,4,8,16,16}
};
static_assert(sizeof(font)/7+1==sizeof(alphabet));
// Display numerals use a separate 10 by 15 face, including a tabular 1.
constexpr uint16_t digits[][15]={
 {252,510,1023,903,903,903,903,903,903,903,903,903,1023,510,252},
 {56,120,248,504,440,56,56,56,56,56,56,56,56,510,510},
 {252,510,1023,903,7,7,14,28,56,112,224,448,896,1023,1023},
 {510,1023,903,7,7,14,124,126,15,7,7,903,1023,510,252},
 {14,30,62,126,238,462,910,910,910,1023,1023,14,14,14,14},
 {1023,1023,896,896,896,1020,1022,911,7,7,7,903,1023,510,252},
 {126,254,448,896,896,1020,1022,911,903,903,903,903,1023,510,252},
 {1023,1023,7,14,14,28,28,56,56,112,112,224,224,224,224},
 {252,510,1023,903,903,903,510,252,510,903,903,903,1023,510,252},
 {252,510,1023,903,903,903,903,967,511,255,7,7,14,508,504}
};
void digit(int n,int x,int y,int w,int h,uint16_t c) {
    if(n<0||n>9){faults|=2;return;}
    for(int j=0;j<h;++j)for(int i=0;i<w;++i)
        if((digits[n][j*15/h]>>(9-i*10/w))&1)box(x+i,y+j,1,1,c);
}
int advance(char ch,int mode) {
    if(ch==' ')return mode==2?1:mode?2:4;
    if(ch=='~'||ch=='.'||ch==':')return 3;
    if(ch=='I')return 4;
    return 6;
}
int width(const char* s,int mode=0) {
    int w=0;
    for(int i=0;i<64&&s[i];++i)w+=advance(s[i],mode);
    return w?w-1:0;
}
void text(const char*s,int x,int y,int room,uint16_t c,int align=0,int scale=1) {
    int mode=0;
    while(mode<2 && width(s,mode)*scale>room)++mode;
    if(width(s,mode)*scale>room && scale==2){scale=1;mode=0;}
    while(mode<2 && width(s,mode)*scale>room)++mode;
    if(width(s,mode)*scale>room && s[0]=='O'&&s[1]=='U'&&s[2]=='T'&&s[3]==' ')s+=4;
    int w=width(s,mode)*scale;
    if(w>room){faults|=4;return;}
    x+=align==1?(room-w)/2:align==2?room-w:0;
    for(int i=0;i<64&&s[i];++i){
        char ch=s[i];
        int k=0;
        while(alphabet[k]&&alphabet[k]!=ch)++k;
        if(!alphabet[k]){faults|=8;return;}
        int step=advance(ch,mode);
        int trim=step==3?2:step==4?1:0;
        for(int j=0;j<7;++j)for(int col=0;col<5;++col)
            if(font[k][j]&(16>>col))box(x+(col-trim)*scale,y+j*scale,scale,scale,c);
        x+=step*scale;
    }
}
void position(int x,int n,bool pair,uint16_t c){
    if(pair)digit(n/10,x-22,12,20,30,c);
    digit(n%10,x+(pair?2:-10),12,20,30,c);
}
constexpr uint16_t mint=rgb(99,234,201), tile=rgb(19,35,43);
void number(int n,int x,int y,uint16_t c){
    digit(n/10,x,y,10,15,c);
    digit(n%10,x+12,y,10,15,c);
}
void configPage(const View& v) {
    text("CONFIG",2,3,80,mint,0,2);
    text(v.destination,82,7,76,gold,2);
    const char* labels[]={"BEATS|BAR","BARS|PTN","PTN|LOOP"};
    for(int i=0;i<3;i++){
        int y=23+27*i;
        bool focus=i==v.cursor;
        box(1,y,158,24,focus?mint:tile);
        text(labels[i],6,y+5,112,focus?ink:paper,0,2);
        number(v.config[i],131,y+4,focus?ink:gold);
    }
    text(v.cursor==2?"PUSH TO SAVE":"PUSH FOR NEXT",2,105,156,mint,1);
    text("TURN VALUE  ~  OUT CANCEL",2,118,156,muted,1);
}
void channelPage(const View& v) {
    // Keep the live position visible while scrolling or auditioning an output.
    const char position[]={'P',char('0'+v.pattern/10),char('0'+v.pattern%10),' ',
        'B','A','R',' ',char('0'+v.bar/10),char('0'+v.bar%10),' ',
        'B','E','A','T',' ',char('0'+v.beat/10),char('0'+v.beat%10),0};
    text(position,2,2,110,muted);
    text(v.tempo,115,2,43,paper,2);
    const bool edit=v.page==Ratio;
    for(int i=0;i<6;i++) {
        int x=2+26*i;
        bool here=v.cursor==i;
        char name[]={char('A'+v.firstChannel+i),0};
        box(x,14,25,32,here?mint:tile);
        if(here && edit)box(x+2,16,21,28,tile);
        text(name,x,17,25,here?(edit?mint:ink):paper,1,2);
        text(v.ratios[i],x,35,25,here&&!edit?ink:muted,1);
        if(v.pending&(1<<i))box(x,47,25,2,gold);
    }
    text(v.destination,2,56,52,mint,0,2);
    box(57,52,102,22,edit?gold:tile);
    text(v.target,59,56,98,edit?ink:paper,1,2);
    text(v.message,2,79,156,gold,1);
    // The thin line tracks the current bar. Keep individual beats legible in odd meters.
    for(int i=0;i<v.beats;++i) {
        int x=2+157*i/v.beats;
        box(x,92,2+157*(i+1)/v.beats-x-1,5,i+1==v.beat?paper:i<v.beat?played:rule);
    }
    box(2,99,156*v.fraction/255,2,mint);
    box(1,107,158,20,tile);
    text(edit?"TURN RATIO ~ PUSH SET":"TURN CH ~ PUSH RATIO",2,114,156,edit?gold:mint,1);
}
}
extern "C" View* view(){return &state;}
extern "C" const uint16_t* pixels(){return fb;}
extern "C" int render(){
    const View& v=state;
    faults=0;
    if(v.bars<1||v.bars>32||!v.bar||v.bar>v.bars||v.pattern<1||v.pattern>99||
       v.beat<1||v.beat>(v.beats?v.beats:4)||v.beats>16)return 16;
    box(0,0,W,H,ink);
    if(v.page==Channels || v.page==Ratio){
        if(v.cursor>5||!v.beats||v.firstChannel>6)return 16;
        channelPage(v);
        return faults;
    }
    if(v.page==Config){
        if(v.cursor>2)return 16;
        configPage(v);
        return faults;
    }
    box(53,3,1,39,rule); box(107,3,1,39,rule);
    text("PATTERN",0,2,53,paper,1);
    text("BAR",54,2,53,paper,1);
    text("BEAT",108,2,52,gold,1);
    position(27,v.pattern,true,paper);position(81,v.bar,true,paper);position(134,v.beat,v.beat>=10,gold);
    bool last=v.bar==v.bars;
    for(int i=0;i<v.bars;++i){
        int x=2+i*157/v.bars;
        int n=(i+1)*157/v.bars+2-x-1-((i%4==3&&i+1<v.bars)?1:0);
        bool here=i+1==v.bar;
        box(x,46,n,6,here?(last?gold:paper):i<v.bar?played:rule);
        if(here)box(x,53,(n*v.fraction+127)/255,2,gold);
    }
    text(v.length,2,58,58,muted);
    text(v.next,62,58,96,last?gold:paper,2);
    box(2,69,156,1,rule);box(76,73,1,34,rule);
    text(v.source,2,73,73,muted);
    text(v.destination,80,73,79,gold);
    int x=2;
    for(int i=0;i<6&&v.tempo[i];++i){
        if(v.tempo[i]=='.'){box(x,101,4,4,paper);x+=6;}
        else{digit(v.tempo[i]-'0',x,84,14,21,paper);x+=16;}
    }
    if(x>77)faults|=32;
    text(v.target,80,width(v.target,2)<=39?88:91,79,paper,0,2);
    box(1,111,158,16,v.highlight?gold:dark);
    text(v.message,2,115,156,v.highlight?ink:paper,1);
    return faults;
}
