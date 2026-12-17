/* Bank files share the existing private per-script directory. A bank is
 * published by one rename and is usable only with this exact voice and list. */
#ifndef LX06_GREETING_BANK_H
#define LX06_GREETING_BANK_H
#include "../model-adapter/edge-tts/voices.h"
#include <stdint.h>
#define GB_ROWS 5
#define GB_CLIP (384u*1024u)
#define GB_CAP (1024u*1024u)
struct gb_clip { uint32_t offset,bytes,rate,channels; };
struct gb_header {
    char magic[8],voice[32],text[GREETING_TEXT_BYTES];
    uint32_t count;
    struct gb_clip clip[GB_ROWS];
};
struct gb_list {int count; char row[GB_ROWS][GREETING_TEXT_BYTES];};
static inline int gb_parse(const char *raw,struct gb_list *list){
    memset(list,0,sizeof *list);
    if(!raw||strlen(raw)>=GREETING_TEXT_BYTES)return -1;
    while(*raw){
        const char *end=raw+strcspn(raw,"\n\r|"),*last=end;
        while(raw<last&&(*raw==' '||*raw=='\t'))raw++;
        while(last>raw&&(last[-1]==' '||last[-1]=='\t'))last--;
        if(last>raw){
            int dup=0;
            for(int i=0;i<list->count;i++)
                if(strlen(list->row[i])==(size_t)(last-raw)&&!memcmp(list->row[i],raw,last-raw))dup=1;
            if(!dup){
                if(list->count==GB_ROWS)return -1;
                memcpy(list->row[list->count++],raw,last-raw);
            }
        }
        raw=end+(*end!=0);
    }
    return 0;
}
static inline int gb_open(const char *name,const char *voice,const char *raw,int count,int index,struct gb_clip *clip){
    if(!voice||!raw||count<1||index<0||index>=count||count>GB_ROWS)return -1;
    int dir=greeting_script_dir(name,0);
    if(dir<0)return -1;
    int fd=openat(dir,GREETING_FILE,O_RDONLY|O_NOFOLLOW|O_CLOEXEC|O_NONBLOCK);
    close(dir);
    if(fd<0)return -1;
    GREETING_STAT st;struct gb_header h;
    if(GREETING_FSTAT(fd,&st)||!S_ISREG(st.st_mode)||st.st_uid||st.st_nlink!=1||
       (st.st_mode&0777)!=0600||st.st_size>GB_CAP||
       pread(fd,&h,sizeof h,0)!=sizeof h||memcmp(h.magic,"LX06GB1",8)||
       strncmp(h.voice,voice,sizeof h.voice)||strncmp(h.text,raw,sizeof h.text)||h.count!=(unsigned)count)goto bad;
    unsigned end=sizeof h;
    for(int i=0;i<count;i++){
        struct gb_clip r=h.clip[i];
        if(r.offset!=end||!r.bytes||r.bytes>GB_CLIP||(r.channels!=1&&r.channels!=2)||
           r.bytes%(2*r.channels)||(r.rate!=8000&&r.rate!=16000&&r.rate!=24000&&r.rate!=48000))goto bad;
        end+=r.bytes;
    }
    if(st.st_size!=end)goto bad;
    *clip=h.clip[index];return fd;
bad:
    close(fd);return -1;
}
#endif
