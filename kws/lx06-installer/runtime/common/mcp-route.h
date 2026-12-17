/* Use an installed script's own route. Never take a path from tool arguments. */
#ifndef LX06_MCP_ROUTE_H
#define LX06_MCP_ROUTE_H
#include <errno.h>
#include <fcntl.h>
#include <unistd.h>
#include <sys/stat.h>
#ifndef LX06_ROUTE_DIR
#define LX06_ROUTE_DIR "/data/lx06/script-settings"
#endif
static int lx06_direct(const char *name) {
    const char *base=strrchr(name,'/');
    if(base)name=base+1;
    int local=!strcmp(name,"mijia_mcp.sh")||!strcmp(name,"mcp_task_watch.sh")||
              !strcmp(name,"online_music_mcp.sh")||!strcmp(name,"kids_story_mcp.sh");
    if(!*name || strlen(name)>80 || strspn(name,"abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789._-")!=strlen(name))return local;
    char path[256],raw[16385],mode[16];
    snprintf(path,sizeof(path),"%s/%s.json",LX06_ROUTE_DIR,name);
    int fd=open(path,O_RDONLY|O_CLOEXEC|O_NOFOLLOW|O_NONBLOCK);
    if(fd<0)return local;
    struct stat st;
    ssize_t n=(!fstat(fd,&st)&&S_ISREG(st.st_mode)&&st.st_uid==geteuid()&&!(st.st_mode&0022))?read(fd,raw,sizeof raw):-1;
    close(fd);
    if(n>0 && (size_t)n<sizeof raw){
        xz_json_doc *doc=calloc(1,sizeof(*doc));
        if(doc&&!xz_json_parse(doc,raw,n)&&!xz_json_get_string(doc,doc->root,"mcp_route",mode,sizeof mode)){
            if(!strcmp(mode,"local"))local=1;
            if(!strcmp(mode,"ai"))local=0;
        }
        free(doc);
    }
    return local;
}

/* Fast ASR candidate selection. The installed home adapter validates the
 * original complete phrase again before giving it to the Xiaomi service. */
static inline int lx06_clock_intent(const char *text) {
    if(!text || !*text || strlen(text)>=192 || strpbrk(text,"\r\n\t?;"))return 0;
    const char *deny[]={"不要","不用","不许","不想","别","如果","假如","假设","翻译","怎么","为什么","如何","什么是","意思","能否","吗","几点","多少","什么时候","取消","删除","清空","查一下","查询","有没有","还有","已经","忘记","设置了","定了","订了","然后","顺便","并且","同时","以及","再帮我","打开","关掉","关闭","开灯","关灯","解锁","开门","门禁","玻璃门","小区门","门锁","支付","付款","发消息","打电话","说过","复述","举例","比如","故事","播放","学习","教学","教我","？","；",NULL};
    const char *intent[]={"闹钟","闹铃","叫醒","喊醒","叫我","喊我","提醒","计时",NULL};
    const char *units[]={"点","时","分","秒","刻钟","钟头","个钟","天后","天以后","周后","周以后","个月后",":","：",NULL};
    const char *numbers[]={"零","〇","一","二","两","三","四","五","六","七","八","九","十","百","半",NULL};
    int has_time=0, number=strpbrk(text,"0123456789")!=NULL, clock=0;
    for(int i=0;intent[i];i++)if(strstr(text,intent[i])){clock=1;break;}
    if(!clock)return 0;
    for(int i=0;deny[i];i++)if(strstr(text,deny[i]))return 0;
    for(int i=0;units[i];i++)if(strstr(text,units[i])){has_time=1;break;}
    for(int i=0;!number && numbers[i];i++)if(strstr(text,numbers[i]))number=1;
    return has_time && number;
}

/* Mirror mijia_mcp.sh phrase_key. Only a whole ASR final may claim a row.
 * Do not pass a target path to the caller. The script must look it up again. */
static inline void lx06_home_key(char *out,const char *s) {
    static const char *const prefix[]={"请帮我","麻烦帮我","帮我","请给我","给我","请","再",NULL};
    static const char *const tail[]={" ","\t",".","?","!","。","？","！",NULL};
    s+=strspn(s," \t");
    for(int i=0;prefix[i];i++) {
        size_t n=strlen(prefix[i]);
        if(!strncmp(s,prefix[i],n)){s+=n;break;}
    }
    size_t n=strlen(s);
    for(int i=0;tail[i];){
        size_t k=strlen(tail[i]);
        if(k<=n && !memcmp(s+n-k,tail[i],k)){n-=k;i=0;}
        else i++;
    }
    while(n){
        if(n>=3 && !memcmp(s,"的",3)){s+=3;n-=3;}
        else {*out++=*s++;--n;}
    }
    *out=0;
}

enum lx06_binding { LX06_NONE, LX06_NATIVE, LX06_QUERY, LX06_UNSUPPORTED, LX06_SCRIPT };
static inline enum lx06_binding lx06_home_binding(const char *name,const char *text) {
    if(!name || strcmp(name,"mijia_mcp.sh") || !text || !*text ||
       strlen(text)>255 || strpbrk(text,"\r\n\t"))return LX06_NONE;
    char key[256];
    lx06_home_key(key,text);
    if(!*key)return LX06_NONE;
    int fd=open(LX06_ROUTE_DIR "/mijia_mcp.sh.json",O_RDONLY|O_CLOEXEC|O_NOFOLLOW|O_NONBLOCK);
    if(fd<0)return LX06_NONE;
    char raw[8193],rows[2060]="{\"rows\":";
    const size_t prefix=sizeof("{\"rows\":")-1;
    struct stat st;
    ssize_t n=(!fstat(fd,&st) && S_ISREG(st.st_mode) && st.st_uid==geteuid() &&
               !(st.st_mode&0022) && st.st_size>0 && st.st_size<(off_t)sizeof raw)
               ?read(fd,raw,sizeof raw):-1;
    close(fd);
    if(n<=0 || n!=st.st_size)return LX06_NONE;
    xz_json_doc *doc=calloc(1,sizeof(*doc));
    enum lx06_binding result=LX06_NONE;
    if(!doc || xz_json_parse(doc,raw,(size_t)n) ||
       xz_json_get_string(doc,doc->root,"manual_devices",rows+prefix,sizeof rows-prefix-1))goto done;
    strcat(rows,"}");
    if(xz_json_parse(doc,rows,strlen(rows)))goto done;
    int items=xz_json_object_get(doc,doc->root,"rows");
    if(items<0 || doc->tokens[items].type!=XZ_JSON_ARRAY)goto done;
    int count=0;
    for(int row=doc->tokens[items].first_child;row>=0;row=doc->tokens[row].next_sibling) {
        int f=xz_json_object_get(doc,row,"fields");
        char label[193],target[96],kind[48]={0};
        if(++count>16 || f<0 || xz_json_get_string(doc,f,"name",label,sizeof label) ||
            xz_json_get_string(doc,f,"target",target,sizeof target)){result=LX06_NONE;break;}
        if(xz_json_object_get(doc,f,"kind")>=0 && xz_json_get_string(doc,f,"kind",kind,sizeof kind))continue;
        if(*kind && strcmp(target,"native_query") && !strchr(label,',') && !strstr(label,"，"))continue;
        enum lx06_binding binding=LX06_NONE;
        if(!strcmp(target,"native"))binding=LX06_NATIVE;
        else if(!strcmp(target,"native_query"))binding=LX06_QUERY;
        else if(!strcmp(target,"unsupported"))binding=LX06_UNSUPPORTED;
        else if(strlen(target)>3 && !strcmp(target+strlen(target)-3,".sh") && target[0]!='.' &&
                strspn(target,"abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789._-")==strlen(target))
            binding=LX06_SCRIPT;
        if(binding==LX06_NONE)continue;
        if(binding==LX06_SCRIPT && (strchr(text,'?') || strstr(text,"？") || strstr(text,"不要") ||
           strstr(text,"不许") || strstr(text,"如果") || strstr(text,"假如") || strstr(text,"翻译")))continue;
        for(char *alias=label;alias;){
            char *next=strchr(alias,','),*full=strstr(alias,"，");
            if(full && (!next || full<next))next=full;
            if(next){size_t k=*next==','?1:3;*next=0;next+=k;}
            char normalized[193];
            lx06_home_key(normalized,alias);
            if(!strcmp(key,normalized)){
                if(result!=LX06_NONE){result=LX06_NONE;goto done;}
                result=binding;
            }
            alias=next;
        }
    }
done:
    free(doc);
    return result;
}

static inline int lx06_home_intent(const char *text) {
    if(lx06_clock_intent(text))return 1;
    const char *verbs[]={"开","关","调","升高","降低","拉上","拉下","拉开","启动","停止","设置","模式","状态","温度","湿度","亮度","几度",NULL};
    const char *devices[]={"灯","窗帘","空调","风扇","插座","加湿器","扫地机","热水器","地暖","净化器","新风","室内","家里","卧室","客厅","书房","厨房","阳台",NULL};
    const char *deny[]={"不要","别开","别关","不用","如果","假如","为什么","怎么用","教我","新闻","天气","故事","播放","翻译","歌词","提醒我","定时",NULL};
    for(int i=0;deny[i];i++)if(strstr(text,deny[i]))return 0;
    for(int i=0;devices[i];i++)if(strstr(text,devices[i])){
        for(int j=0;verbs[j];j++)if(strstr(text,verbs[j]))return 1;
    }
    return 0;
}

static inline int lx06_task_match(const char *name,const char *text){
    if(strcmp(name,"mcp_task_watch.sh")||!text||!*text||strlen(text)>240)return 0;
    char word[241],aliases[256]="运行后台测试",raw[8193];
    strcpy(word,text);
    size_t n=strlen(word);
    while(n&&strchr(" .?!",word[n-1]))word[--n]=0;
    if(n>=3&&(!strcmp(word+n-3,"。")||!strcmp(word+n-3,"！")||!strcmp(word+n-3,"？")))word[n-3]=0;
    int fd=open(LX06_ROUTE_DIR "/mcp_task_watch.sh.json",O_RDONLY|O_CLOEXEC|O_NOFOLLOW|O_NONBLOCK);
    if(fd>=0){
        ssize_t r=read(fd,raw,sizeof raw);close(fd);
        xz_json_doc *doc=calloc(1,sizeof(*doc));
        int ok=r>0&&r<(ssize_t)sizeof raw&&doc&&!xz_json_parse(doc,raw,r)&&
            !xz_json_get_string(doc,doc->root,"official_command",aliases,sizeof aliases);
        free(doc);
        if(!ok)return 0;
    } else if(errno!=ENOENT)return 0;
    for(char *p=aliases;*p;){
        char *q=strchr(p,','),*cn=strstr(p,"，");
        if(cn&&(!q||cn<q))q=cn;
        size_t size=q?(size_t)(q-p):strlen(p);
        if(size&&size==strlen(word)&&!memcmp(word,p,size))return 1;
        if(!q)break;
        p=q+(*q==','?1:3);
    }
    return 0;
}
#endif
