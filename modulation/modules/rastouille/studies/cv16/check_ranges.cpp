#include <initializer_list>
#include "ranges.cpp"
#include <cassert>
#include <cmath>
#include <cstdio>

int main() {
    int renders=0;
    for (int unipolar : {0,1}) {
        for (int code=0;code<=65535;code++)
            assert(quantize(decode(code,unipolar),unipolar)==code);
        assert(levelVolts(0,1,unipolar)==(unipolar?0:-5));
        assert(levelVolts(1,1,unipolar)==(unipolar?10:5));
        assert(levelVolts(1,-1,unipolar)==levelVolts(0,1,unipolar));
        for (int env : {0,1}) for (int model=0;model<(env?6:7);++model)
            for (float level : {-1.f,0.f,.5f,1.f}) for (int sr : {8000,32000})
                for (float hz : {2.f,16.f,110.f,440.f,1024.f}) {
                    float *v=render(env,model,unipolar,level,.35f,65,hz/sr,sr);
                    assert(v);
                    int rising=0;
                    float middle=unipolar?5:0;
                    for (int i=0;i<sr;i++) {
                        assert(v[i]>=(unipolar?0:-5) && v[i]<(unipolar?10:5));
                        if (!level) assert(v[i]==0);
                        if (i && v[i-1]<middle && v[i]>=middle) rising++;
                    }
                    if (model==6 && level==1) assert(std::abs(rising-hz)<=1);
                    ++renders;
                }
    }
    assert(!render(1,6,0,1,.5f,0,.1f,400));
    assert(!render(0,6,0,1,.5f,0,.1f,capacity+1));
    printf("PASS · %d one-second renders, both DAC ranges, 8 and 32 kHz, all 131072 code round trips\n",renders);
}
