#ifndef DC_EDGE_LEVEL_H
#define DC_EDGE_LEVEL_H
#include <stdint.h>
#include <string.h>
/* Pre-mixer calibration measured on decoded 24 kHz speech. The ALSA notify
 * control owns master volume and changes while a sentence is playing. */
static inline int dc_edge_level(const char *voice){
    if(!voice||!*voice)return 0;
    static const struct {const char *id;int q10;} levels[]={
        {"Yunyang",3850},{"Yunxi",3100},{"Yunjian",2610},
        {"Yunxia",2610},{"Xiaoyi",2320},{"Xiaoxiao",1620}
    };
    for(unsigned i=0;i<sizeof(levels)/sizeof(levels[0]);++i)
        if(!strcmp(voice,levels[i].id))return levels[i].q10;
    return 0;
}
/* Continuous soft knee. Independent of framing or player backpressure. */
static inline int16_t dc_edge_sample(int16_t in,int gain){
    int magnitude=(in<0?-(int)in:in);
    int y=(magnitude*gain+512)/1024;
    if(y>22000){
        int extra=y-22000;
        y=22000+extra*9500/(extra+9500);
    }
    return (int16_t)(in<0?-y:y);
}
#endif
