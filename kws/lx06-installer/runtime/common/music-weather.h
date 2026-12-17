#ifndef LX06_MUSIC_WEATHER_H
#define LX06_MUSIC_WEATHER_H
#include <string.h>

/* Match the command before looking at its title. A missing provider or
 * a failed music lookup must never turn a title into a network query.
 * Keep in sync with music_request in network-search-mcp.sh.tpl. */
static inline const char *lx06_media_command(const char *s) {
    static const char *const fillers[] = {"小爱同学","麻烦","请","帮我","给我","嗯","哦","呃",
        "，","。","、",",","."," ","!", "！","?", "？",NULL};
    for (;;) {
        const char *const *p;
        for (p=fillers; *p && strncmp(s,*p,strlen(*p)); ++p) {}
        if (!*p) return s;
        s+=strlen(*p);
    }
}

/* These are literal aliases. The media script owns action resolution. */
static inline const char *lx06_video_key(const char *s) {
    if (!strncmp(s,"抖音",strlen("抖音")) || !strncmp(s,"视频",strlen("视频"))) return "video_channel_words";
    if (!strncmp(s,"哔哩哔哩",strlen("哔哩哔哩")) ||
        ((*s=='b'||*s=='B')&&!strncmp(s+1,"站",strlen("站")))) return "video_channel_words";
    return NULL;
}
static inline int lx06_video_alias(const char *text, char *rules) {
    char speech[513];
    if (strlen(text)>=sizeof speech) return 0;
    strcpy(speech,text);
    for (int i=0;i<2;i++) {
        char *s=i?rules:speech,*out=s;
        while (*s) {
            if (!strncmp(s,"，",3)) {*out++=',';s+=3;}
            else if (!strncmp(s,"＝",3)) {*out++='=';s+=3;}
            else if (*s==' '||*s=='\t'||*s=='\r') ++s;
            else *out++=*s++;
        }
        *out=0;
    }
    if (speech[0]=='b') speech[0]='B';
    char *line=rules;
    while(line) {
        char *row=line;
        line=strchr(row,'\n');
        if(line)*line++=0;
        while(row){
            char *word=row;
            row=strchr(word,',');
            if(row)*row++=0;
            if(*word=='b')*word='B';
            size_t n=strlen(word);
            if(n&&!strncmp(speech,word,n)&&speech[n])return 1;
        }
    }
    return 0;
}

static inline int lx06_music_request(const char *s) {
    static const char *const play[] = {"播放","放一首","放首","来一首","来首","点一首","点首",
        "我要听","我想听","想听","要听","听","放一下","放一曲","来一曲","播一首","播首",
        "随便播放","随便放","随机播放","放点","放些","开点","来点","来些",NULL};
    const char *const *p;
    s=lx06_media_command(s);
    if (!strncmp(s,"听说",strlen("听说"))) return 0;
    for (p=play; *p; ++p) {
        size_t n=strlen(*p);
        if (!strncmp(s,*p,n) && s[n]) return 1;
    }
    return 0;
}
#endif
