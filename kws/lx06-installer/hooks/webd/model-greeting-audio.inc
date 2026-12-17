/* Read the exact local greeting clip. This endpoint never synthesizes text
 * and never accepts paths. The logged-in browser supplies the saved list,
 * voice and row to guard against a stale page or concurrent replacement. */
#include "../../runtime/common/greeting-bank.h"
static void model_wav_word(unsigned char *p,unsigned n) {
    for(int i=0;i<4;i++){p[i]=(unsigned char)n;n>>=8;}
}
static void h_model_greeting_audio(int fd,const char *head,const char *body,size_t length) {
    char flag[8],app[65],label[96],text[GREETING_TEXT_BYTES],row[GREETING_TEXT_BYTES];
    hdr_get(head,"X-LX06-Greeting-Preview",flag,sizeof flag);
    if(strcmp(flag,"1")||!length||length>4096||memchr(body,0,length)){
        app_http_error(fd,400,"试听请求无效");return;
    }
    xz_json_doc doc;
    if(xz_json_parse(&doc,body,length)){app_http_error(fd,400,"试听条目无效");return;}
    int bad=xz_json_get_string(&doc,doc.root,"name",app,sizeof app)||
            xz_json_get_string(&doc,doc.root,"voice",label,sizeof label)||
            xz_json_get_string(&doc,doc.root,"list",text,sizeof text)||
            xz_json_get_string(&doc,doc.root,"text",row,sizeof row);
    xz_json_destroy(&doc);
    struct gb_list list;
    if(bad||(strcmp(app,"super_xiaoai_account.sh")&&strcmp(app,"deepseek_account.sh")&&
             strcmp(app,"chatgpt_account.sh")&&strcmp(app,"grok_account.sh"))||
       !edge_voice(label)||gb_parse(text,&list)||!list.count){
        app_http_error(fd,400,"请检查助手和播报声音");return;
    }
    const char *voice=edge_voice(label);
    int idx=0;
    while(idx<list.count&&strcmp(list.row[idx],row))idx++;
    if(idx==list.count){app_http_error(fd,409,"请先保存这条问候再试听");return;}
    struct gb_clip clip={0};
    int audio=gb_open(app,voice,text,list.count,idx,&clip);
    if(audio<0&&!*voice&&list.count==1){
        audio=greeting_open(app,row,&clip.rate,&clip.channels,&clip.bytes);
        clip.offset=GREETING_TEXT_BYTES+44;
    }
    if(audio<0){app_http_error(fd,409,"未找到匹配的音频，请再次保存后试听");return;}
    unsigned char wav[44]="RIFF    WAVEfmt ";
    model_wav_word(wav+4,36+clip.bytes);
    model_wav_word(wav+16,16);
    wav[20]=1;wav[22]=(unsigned char)clip.channels;
    model_wav_word(wav+24,clip.rate);
    model_wav_word(wav+28,clip.rate*clip.channels*2);
    wav[32]=(unsigned char)(clip.channels*2);wav[34]=16;
    memcpy(wav+36,"data",4);model_wav_word(wav+40,clip.bytes);
    char header[224];
    int n=snprintf(header,sizeof header,"HTTP/1.1 200 OK\r\nContent-Type: audio/wav\r\nContent-Length: %u\r\n"
        "Cache-Control: no-store\r\nX-Content-Type-Options: nosniff\r\nConnection: close\r\n\r\n",clip.bytes+44);
    if(n>0&&(size_t)n<sizeof header&&!write_all(fd,header,(size_t)n)&&!write_all(fd,wav,sizeof wav)){
        char chunk[4096];
        while(clip.bytes){
            ssize_t got=pread(audio,chunk,clip.bytes>sizeof chunk?sizeof chunk:clip.bytes,clip.offset);
            if(got<0&&errno==EINTR)continue;
            if(got<=0||write_all(fd,chunk,got))break;
            clip.bytes-=(unsigned)got;clip.offset+=(unsigned)got;
        }
    }
    close(audio);
}
