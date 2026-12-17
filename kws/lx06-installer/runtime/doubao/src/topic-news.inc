/* Specific news queries. Keep provider URLs fixed and never follow story links. */
/* Drop spoken qualifiers between a place/subject and an event, never
 * remove every 的 from a name (e.g. 美的集团 or 我的世界). */
static void news_spoken_links(char *s) {
    static const char *const modifiers[]={
        "最新发生的","最近发生的","刚刚发生的","刚才发生的","新发生的","最新的","最近的",
        "近期的","刚刚的","刚才的","刚发生的","发生的","最新","最近",NULL};
    static const char *const events[]={
        "地震","余震","震情","震后","灾情","抢险","救灾","救援","洪水","洪灾","暴雨","暴雪",
        "台风","山火","火灾","事故","疫情","交通","天气","经济","政策","比赛","赛事","选举",NULL};
    for(char *p=s;*p;){
        size_t width=1;
        if((unsigned char)*p>=0xc0){
            while(((unsigned char)p[width]&0xc0)==0x80)width++;
        }
        if(p-s>=6){
            char *q=p+strspn(p," ");
            if(!strncmp(q,"的",3))q+=3;
            q+=strspn(q," ");
            int modifier=0;
            for(int j=0;modifiers[j];j++){
                size_t n=strlen(modifiers[j]);
                if(!strncmp(q,modifiers[j],n)){
                    q+=n;modifier=1;break;
                }
            }
            q+=strspn(q," ");
            if(modifier && !strncmp(q,"的",3))q+=3;
            q+=strspn(q," ");
            int event=0;
            for(int j=0;q!=p && events[j];j++){
                if(!strncmp(q,events[j],strlen(events[j]))){event=1;break;}
            }
            if(q>p && *q && (event || (modifier && strlen(q)>=6))){
                memmove(p,q,strlen(q)+1);
                continue;
            }
        }
        p+=width;
    }
}

static void news_subject(char *s) {
    static const char *const prefix[]={
        "能不能帮我","麻烦帮我","请帮我","请给我","我想听听","我想听","我想知道","给我","帮我","请问","请","为我",
        "简单","简要","介绍一下","介绍下","介绍","说一下","说说","讲一下","讲讲","播报一下","播报","播放",
        "搜索一下","搜索","搜一下","搜搜","查询一下","查询","查一下","查查","看看","关于","有关",
        "有没有","有哪些","有什么","最新消息","刚才","最近",
        "今天的","今日的","今天","今日","昨天的","昨日的","昨天","昨日","本周的","这周的","最近的","最新的","最新","刚刚",NULL};
    static const char *const suffix[]={
        "。","？","！","?","!",".","吧","呢","吗","有哪些","有什么","有没有","怎么样","是什么",
        "最新消息","最新进展","最新情况","热点新闻","相关新闻","新闻报道","新闻简报","新闻","头条","要闻",
        "快讯","热点","热搜","相关","最新","最近","的",NULL};
    clean_text_inplace(s);
    char *p=s;
    for(int i=0;prefix[i];){
        size_t n=strlen(prefix[i]);
        if(!strncmp(p,prefix[i],n) && p[n]){
            p+=n;p+=strspn(p," ,");i=0;
        }else i++;
    }
    if(p!=s)memmove(s,p,strlen(p)+1);
    size_t len=strlen(s);
    for(int i=0;suffix[i];){
        size_t n=strlen(suffix[i]);
        if(len>n && !strcmp(s+len-n,suffix[i])){
            s[len-=n]=0;
            while(len && s[len-1]==' ')s[--len]=0;
            i=0;
        }else i++;
    }
    news_spoken_links(s);
}

/* Permit intervening place names and numbers, but require both parts,
 * e.g. 甘肃 + 地震 in 甘肃会宁发生5.8级地震. */
static int news_related(const char *q,const char *title,const char *detail) {
    size_t n=strlen(q);
    if(!n || n>=128)return 0;
    if(strstr(title,q)||strstr(detail,q))return 1;
    for(size_t i=1;i<n;i++){
        if(((unsigned char)q[i]&0xc0)==0x80)continue;
        const char *right=q+i;
        if(q[i]==' ')right+=strspn(right," ");
        else if(i<6 || n-i<6)continue;
        if(!*right)continue;
        char left[128];memcpy(left,q,i);left[i]=0;
        if((strstr(title,left)||strstr(detail,left)) &&
           (strstr(title,right)||strstr(detail,right)))return 1;
    }
    return 0;
}

struct news_item {
    int stamp;
    char title[384],summary[512],source[96];
};
struct news_list {
    int first,last,count;
    struct news_item items[3];
};

/* Compare in Beijing time. RSS uses GMT or +0800, CCTV uses local time. */
static int news_stamp(const char *s,int rss,int first,int last) {
    int y,m,d,h,minute,sec,shift=0;
    if(rss){
        char month[10],zone[10];
        const char *p=strchr(s,',');
        if(!p || sscanf(p+1," %2d %9s %4d %2d:%2d:%2d %9s",&d,month,&y,&h,&minute,&sec,zone)!=7)return -1;
        if(!strcmp(zone,"GMT") || !strcmp(zone,"+0000"))shift=8;
        else if(strcmp(zone,"+0800"))return -1;
        static const char *const months[]={"Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"};
        for(m=1;m<=12 && strcmp(month,months[m-1]);m++);
        if(m>12 && strstr(month,"月"))m=atoi(month);
    } else if(sscanf(s,"%4d-%2d-%2d %2d:%2d:%2d",&y,&m,&d,&h,&minute,&sec)!=6)return -1;
    if(y<2000||y>2099||m<1||m>12||d<1||d>31||h<0||h>=24||minute<0||minute>=60||sec<0||sec>=60)return -1;
    time_t now=time(NULL)+8*3600;
    for(int day=last;day>=first;day--){
        time_t t=now+day*86400;
        struct tm cn,src;
        if(!gmtime_r(&t,&cn))continue;
        t+=((h+shift)%24-cn.tm_hour)*3600+(minute-cn.tm_min)*60+sec-cn.tm_sec;
        if(t>now+300)continue;
        t-=shift*3600;
        if(gmtime_r(&t,&src) && src.tm_year==y-1900 && src.tm_mon==m-1 && src.tm_mday==d)
            return (day-first)*86400+((h+shift)%24)*3600+minute*60+sec;
    }
    return -1;
}

static int news_field(const char *p,const char *end,const char *open,const char *close,char *out,size_t cap) {
    out[0]=0;
    const char *a=strstr(p,open);
    if(!a || a>=end)return 0;
    a+=strlen(open);
    const char *b=strstr(a,close);
    if(!b || b>end || b-a>8192)return 0;
    decode_xml_text(a,(size_t)(b-a),out,cap);
    return *out!=0;
}

static void news_collect(struct news_list *list,const char *q,const char *page,int rss) {
    const char *marker=rss?"<item>":"id=\"web_content_";
    const char *p=page;
    while((p=strstr(p,marker))){
        p+=strlen(marker);
        const char *end=strstr(p,rss?"</item>":marker);
        if(!end && rss)break;
        if(!end)end=p+strlen(p);
        struct news_item item={0};
        char date[96],summary[4096];
        if(!news_field(p,end,rss?"<pubDate>":"发布时间：",rss?"</pubDate>":"</span>",date,sizeof date))continue;
        item.stamp=news_stamp(date,rss,list->first,list->last);
        if(item.stamp<0)continue;
        if(!news_field(p,end,rss?"<title>":">",rss?"</title>":"</a>",item.title,sizeof item.title) ||
           strlen(item.title)>=sizeof(item.title)-4)continue;
        if(!news_field(p,end,rss?"<description>":"<p class=\"bre\">",rss?"</description>":"</p>",summary,sizeof summary))continue;
        if(strstr(item.title,"...") || strstr(item.title,"…"))continue;
        if(!rss)strcpy(item.source,"央视网");
        else if(rss==1)strcpy(item.source,"中国新闻网");
        else if(!news_field(p,end,"<News:Source>","</News:Source>",item.source,sizeof item.source) ||
                strlen(item.source)>80)strcpy(item.source,"必应新闻");
        char *msn=strstr(item.source," on MSN");if(msn)*msn=0;
        for(char *p=item.title;*p;p++)if(*p=='|')*p=' ';
        char *cut=strstr(summary,"。");
        while(cut && cut-summary<24)cut=strstr(cut+3,"。");
        if(cut)*cut=0;
        if(strlen(summary)>=sizeof item.summary || strlen(summary)<24 ||
           strstr(summary,"...") || strstr(summary,"…") || !strcmp(item.title,summary))continue;
        if(!news_related(q,item.title,summary))continue;
        strcpy(item.summary,summary);
        int pos=0,duplicate=0;
        for(int j=0;j<list->count;j++){
            if(!strcmp(item.title,list->items[j].title)||!strcmp(item.summary,list->items[j].summary))duplicate=1;
            if(list->items[j].stamp>=item.stamp)pos++;
        }
        if(duplicate||pos>=3)continue;
        if(list->count<3)list->count++;
        for(int j=list->count-1;j>pos;j--)list->items[j]=list->items[j-1];
        list->items[pos]=item;
    }
}

static int topic_reports(const char *subject,StrBuf *res,size_t capacity,int first,int last){
    if(capacity<64 || !*subject || first>last || last>0 || last-first>14)return 0;
    if(capacity>1750)capacity=1750;
    char encoded[768],url[1024];
    url_encode(subject,encoded,sizeof encoded);
    struct news_list list={.first=first,.last=last};
    int count=0;
    for(int src=0;src<3 && !count;src++){
        if(!src)snprintf(url,sizeof url,"https://search.cctv.com/search.php?qtext=%s&type=web&sort=date",encoded);
        else if(src==1){
            if(last < -1)continue;
            strcpy(url,"https://www.chinanews.com.cn/rss/scroll-news.xml");
        }else snprintf(url,sizeof url,"https://www.bing.com/news/search?q=%s&format=rss&setlang=zh-Hans",encoded);
        StrBuf page={0};
        if(!https_get(url,&page,src==2?3:2))news_collect(&list,subject,page.buf,src);
        sb_free(&page);
        for(int i=0;i<list.count;i++){
            struct news_item *item=&list.items[i];
            char day[16],by[160];
            if(weather_date(day,first+item->stamp/86400,"%m月%d日"))continue;
            snprintf(by,sizeof by,"%s，%s%02d时%02d分",item->source,day,item->stamp/3600%24,item->stamp/60%60);
            count+=append_news_brief(res,count+1,item->title,item->summary,by,capacity);
        }
        if(count)cache_trace("专题命中","新闻","来源",src==0?"央视网":src==1?"中国新闻网":"必应新闻","");
        list.count=0;
    }
    return count;
}
