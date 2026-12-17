#ifndef LX06_EDGE_VOICES_H
#define LX06_EDGE_VOICES_H
#include <string.h>
/* Values are shared with the script schema. Never interpret unknown settings as stock. */
static inline const char *edge_voice(const char *label){
    if(!label||!strcmp(label,"小爱官方"))return "";
    if(!strcmp(label,"Edge · 晓晓（女声）"))return "Xiaoxiao";
    if(!strcmp(label,"Edge · 晓伊（女声）"))return "Xiaoyi";
    if(!strcmp(label,"Edge · 云希（男声）"))return "Yunxi";
    if(!strcmp(label,"Edge · 云扬（男声）"))return "Yunyang";
    if(!strcmp(label,"Edge · 云健（男声）"))return "Yunjian";
    if(!strcmp(label,"Edge · 云夏（男声）"))return "Yunxia";
    return NULL;
}
#endif
