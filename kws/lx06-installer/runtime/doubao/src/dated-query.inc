/* Calendar normalization at the MCP boundary. Day zero is Beijing today.
 * Only validated date components, coordinates and static IDs enter URLs. */
static int day_offset(const char *s) {
    char date[16];
    if (!s || strlen(s)!=10) return 9999;
    for (int i=-366;i<=366;i++)
        if (!weather_date(date,i,"%Y-%m-%d") && !strcmp(date,s)) return i;
    return 9999;
}
static int requested_dates(const char *q,const char *start,const char *end,int *a,int *b) {
    *a=*start ? day_offset(start) : 0;
    *b=*end ? day_offset(end) : *a;
    char wd[16]; if(weather_date(wd,0,"%u"))return -1;
    int mon=1-atoi(wd);
    /* A duplicated 下 immediately after 查询 can be the verb suffix.
     * Keep bare 下下周 and 查一下 + 下下周 unambiguous. */
    const char *week=strstr(q,"周");
    int prefix=3;
    if(!week){week=strstr(q,"星期");prefix=6;}
    if(!week){week=strstr(q,"礼拜");prefix=6;}
    if(week && !strstr(q,"未来一周") && !strstr(q,"最近一周")){
        const char *stem=week;
        if(stem-q>=3&&!memcmp(stem-3,"个",3))stem-=3;
        if(stem-q>=3&&!memcmp(stem-3,"下",3)){
            mon+=7;
            if(stem-q>=6&&!memcmp(stem-6,"下下",6)){
                int verb=(stem-q>=12&&(!memcmp(stem-12,"查询",6)||!memcmp(stem-12,"查一",6)||!memcmp(stem-12,"看一",6)))||
                         (stem-q>=9&&(!memcmp(stem-9,"查",3)||!memcmp(stem-9,"看",3)||!memcmp(stem-9,"搜",3)));
                if(!verb)mon+=7;
            }
        }else if(stem-q>=3&&!memcmp(stem-3,"上",3))mon-=7;
        const char *p=week+prefix;
        if(!strncmp(p,"末",3)){*a=mon+5;*b=mon+6;}
        else {
            int day=-1;
            const char *days[]={"一","二","三","四","五","六","日","天"};
            for(int i=0;i<8;i++)if(!strncmp(p,days[i],3))day=i>6?6:i;
            if(*p>='1'&&*p<='7')day=*p-'1';
            if(day>=0){ *a=mon+day; if(!strstr(p,"到")&&!strstr(p,"至"))*b=*a; }
            else if(!*start || strstr(q,"本周")||strstr(q,"这周")||strstr(q,"下周")||strstr(q,"上周")){*a=mon;*b=mon+6;}
        }
    } else if(strstr(q,"未来一周")||strstr(q,"未来七天")){*a=0;*b=6;}
    else if(strstr(q,"最近一周")||strstr(q,"过去一周")){*a=-6;*b=0;}
    else if(strstr(q,"未来三天")||strstr(q,"这几天")){*a=0;*b=2;}
    else if(!*start || *a==*b){
        const char *rel[]={"大前天","前天","昨天","昨日","大后天","后天","明天","明日","今天","今日","今晚","明早","昨晚"};
        int value[]={-3,-2,-1,-1,3,2,1,1,0,0,0,1,-1};
        for(unsigned i=0;i<sizeof(value)/sizeof(value[0]);++i)
            if(strstr(q,rel[i])){*a=*b=value[i];break;}
        if(!*start){
            for(const char *p=q;*p;p++){
                if(*p<'0'||*p>'9')continue;
                int y,m,d,n=0;
                char date[16];
                if((sscanf(p,"%4d-%2d-%2d%n",&y,&m,&d,&n)==3||
                    sscanf(p,"%4d/%2d/%2d%n",&y,&m,&d,&n)==3||
                    sscanf(p,"%4d年%2d月%2d%n",&y,&m,&d,&n)==3)&&n>0){
                    snprintf(date,sizeof(date),"%04d-%02d-%02d",y,m,d);
                    *a=*b=day_offset(date);break;
                }
                if(sscanf(p,"%2d月%2d",&m,&d)==2){
                    weather_date(date,0,"%Y");
                    snprintf(date+4,12,"-%02d-%02d",m,d);
                    *a=*b=day_offset(date);break;
                }
            }
        }
    }
    return (*a>366||*b>366||*a>*b||*b-*a>=15)?-1:0;
}
static void archive_news(int a,int b,const char *topic,StrBuf *out){
    if(a>0){sb_append(out,"这个日期还没到，暂时没有当天的新闻。");return;}
    if(b>0)b=0;
    char first[16],last[16];
    weather_date(first,a,"%Y-%m-%d");weather_date(last,b,"%Y-%m-%d");
    if(*topic && !pick_sina_lid(topic)){
        StrBuf reports={0};
        int n=topic_reports(topic,&reports,1750-strlen(topic),a,b);
        if(n){
            sb_appendf(out,"关于“%s”的新闻简报。",topic);
            sb_append(out,reports.buf);
        }
        else sb_append(out,"暂时没有查到对应日期和主题的新闻。");
        sb_free(&reports);
        return;
    }
    int samples=b-a+1;
    if(samples>3)samples=3;
    sb_appendf(out,"%s",first);
    if(a!=b)sb_appendf(out,"至%s",last);
    sb_appendf(out,"人民日报头版%s选摘。",topic);
    int found=0;
    for(int j=0;j<samples;j++){
        int day=samples==1?a:a+(b-a)*j/(samples-1);
        char part[16],url[160],needle[90],date[16];
        if(weather_date(part,day,"%Y%m/%d")||weather_date(date,day,"%m月%d日"))continue;
        snprintf(url,sizeof(url),"https://paper.people.com.cn/rmrb/pc/layout/%s/node_01.html",part);
        snprintf(needle,sizeof(needle),"<a href=\"../../../content/%s/content_",part);
        StrBuf page={0};
        if(!https_get(url,&page,3)){
            const char *p=page.buf;
            while((p=strstr(p,needle))){
                p=strchr(p,'>');if(!p)break;p++;
                const char *z=strchr(p,'<');
                if(!z||z-p>360||strncmp(z,"</a>",4))continue;
                char title[364];memcpy(title,p,z-p);title[z-p]=0;
                clean_text_inplace(title);
                if(!*title||(*topic&&!strstr(title,topic)))continue;
                if(samples>1)sb_appendf(out,"%s，",date);
                sb_appendf(out,"%s。",title);
                if(++found==3||samples>1)break;
            }
        }
        sb_free(&page);
    }
    if(!found)sb_append(out,"没有查到对应日期和主题的报道。");
    else if(found<samples)sb_append(out,"部分日期没有查到匹配报道。");
}
struct forecast_city {const char *name,*id; double lat,lon;};
static const struct forecast_city forecast_places[]={
    {"北京","101010100",39.90,116.40},{"上海","101020100",31.23,121.47},{"天津","101030100",39.12,117.2},
    {"重庆","101040100",29.56,106.55},{"广州","101280101",23.13,113.26},{"深圳","101280601",22.54,114.06},
    {"杭州","101210101",30.27,120.16},{"成都","101270101",30.66,104.06},{"南京","101190101",32.06,118.80},
    {"贵阳","101260101",26.65,106.63},{"遵义","101260201",27.72,106.93},{"武汉","101200101",30.59,114.31},
    {"长沙","101250101",28.23,112.94},{"郑州","101180101",34.75,113.62},{"西安","101110101",34.34,108.94},
    {"苏州","101190401",31.30,120.59},{"昆明","101290101",25.04,102.71},{"哈尔滨","101050101",45.80,126.53},
    {"青岛","101120201",36.07,120.38},{"济南","101120101",36.65,117.12},{"福州","101230101",26.08,119.3},
    {"厦门","101230201",24.48,118.09},{"沈阳","101070101",41.8,123.43},{"合肥","101220101",31.82,117.23},
    {"海口","101310101",20.04,110.32},{"三亚","101310201",18.25,109.51},{NULL,NULL,0,0}
};
static void range_weather(const char *city,const struct forecast_city *place,int a,int b,StrBuf *out){
    char url[320],dates[15][16],rows[15][128]={{0}};
    for(int i=a;i<=b;i++)weather_date(dates[i-a],i,"%Y-%m-%d");
    if(place && b>=0 && a<=14){
        for(int j=0;j<2;j++){
            if((j==0&&a>6)||(j==1&&b<7))continue;
            snprintf(url,sizeof(url),"https://www.weather.com.cn/weather%s/%s.shtml",j?"15d":"",place->id);
            StrBuf page={0};
            if(!https_get(url,&page,3)){
                const char *p=page.buf;
                for(int i=j?7:0;i<=(j?14:6);i++){
                    char date[16],tag[64];weather_date(date,i,"%d");
                    snprintf(tag,sizeof(tag),j?"（%d日）</span>":"<h1>%d日（",atoi(date));
                    p=strstr(p,tag);if(!p)break;
                    if(i<a||i>b)continue;
                    const char *z=strstr(p,"</li>"),*s=strstr(p,"class=\"wea\">"),*t=strstr(p,"class=\"tem\">");
                    if(!z||!s||!t||s>=z||t>=z)continue;
                    s+=strlen("class=\"wea\">");
                    const char *e=strchr(s,'<');
                    if(!e||e<=s||e-s>60||e>z)continue;
                    int hi,lo;
                    if(sscanf(t+strlen("class=\"tem\">"),j?" <em>%d℃</em>/%d℃":" <span>%d</span>/<i>%d℃",&hi,&lo)!=2)continue;
                    snprintf(rows[i-a],128,"%.*s，%d到%d度",(int)(e-s),s,lo,hi);
                }
            }
            sb_free(&page);
        }
    }
    int missing=0;
    for(int i=0;i<=b-a;i++)if(!rows[i][0])missing++;
    double lat=0,lon=0;
    if(place){lat=place->lat;lon=place->lon;}
    else {
        char geo[200];
        if(!cache_read_ttl("geo",city,7*86400,geo,sizeof(geo))){
            const char *ptr=strchr(geo,'|');
            if(!ptr||sscanf(ptr+1,"%lf|%lf",&lat,&lon)!=2)lat=lon=0;
        }
    }
    if(missing && (lat||lon) && lat>=-90 && lat<=90 && lon>=-180 && lon<=180 && b<=15){
        snprintf(url,sizeof(url),"https://api.open-meteo.com/v1/forecast?latitude=%.4f&longitude=%.4f&daily=weather_code,temperature_2m_max,temperature_2m_min&start_date=%s&end_date=%s&timezone=Asia%%2FShanghai",lat,lon,dates[0],dates[b-a]);
        StrBuf fc={0};
        if(!https_get(url,&fc,3)){
            const char *daily=strstr(fc.buf,"\"daily\":");
            if(daily){
                char dates2[15][32],codes[15][32],hi[15][32],lo[15][32];
                int n=parse_json_array_items(daily,"time",dates2,15);
                if(n==parse_json_array_items(daily,"weather_code",codes,15)&&n==parse_json_array_items(daily,"temperature_2m_max",hi,15)&&n==parse_json_array_items(daily,"temperature_2m_min",lo,15)){
                    for(int i=0;i<n&&i<=b-a;i++){
                        if(strcmp(dates[i],dates2[i])||rows[i][0]||strspn(lo[i],"-.0123456789")!=strlen(lo[i])||strspn(hi[i],"-.0123456789")!=strlen(hi[i])||strspn(codes[i],"0123456789")!=strlen(codes[i]))continue;
                        snprintf(rows[i],128,"%s，%s到%s度",wmo_weather_zh(atoi(codes[i])),lo[i],hi[i]);missing--;
                    }
                }
            }
        }
        sb_free(&fc);
    }
    sb_appendf(out,"%s，%s",city,dates[0]);
    if(b!=a)sb_appendf(out,"至%s",dates[b-a]);
    if(missing==b-a+1){sb_append(out,"，暂时没有查到该日期的天气数据。");return;}
    sb_append(out,"天气。");
    for(int i=0;i<=b-a;i++)if(rows[i][0])sb_appendf(out,"%s日，%s。",dates[i]+8,rows[i]);
    if(missing)sb_append(out,"其余日期暂时没有可靠数据。");
}

int db_dated_query(const char *q,const char *kind,const char *start,const char *end,const char *city,const char *topic,char *out,size_t cap){
    int a,b;
    if(requested_dates(q,start,end,&a,&b)){
        snprintf(out,cap,"请指定有效的日期，单次最多查询十五天。");return 0;
    }
    int wx=!strcmp(kind,"weather");
    char subject[128];
    if(!wx){
        snprintf(subject,sizeof subject,"%s",topic);
        news_subject(subject);
        topic=is_general_news_topic(subject) || !strcmp(subject,"大事") ||
              !strcmp(subject,"发生了什么大事") ? "" : subject;
        if(!a && !b){
            if(!*topic)return 1;
            int today=*start || strstr(q,"今天") || strstr(q,"今日") || strstr(q,"今晚");
            for(const char *d=q; !today && *d; ++d){
                int y,m,day;
                if(isdigit((unsigned char)*d) &&
                   (sscanf(d,"%2d月%2d",&m,&day)==2 ||
                    sscanf(d,"%4d-%2d-%2d",&y,&m,&day)==3 ||
                    sscanf(d,"%4d/%2d/%2d",&y,&m,&day)==3))today=1;
            }
            if(!today || pick_sina_lid(topic))return run_news(topic,out,cap);
        }
    }
    char name[128]="",key[320],date[16],until[16];
    const struct forecast_city *place=NULL;
    char label[80]="";
    if(wx && a==b && (strstr(q,"周")||strstr(q,"星期")||strstr(q,"礼拜"))){
        char wd[16],md[16],now[16];
        if(!weather_date(wd,a,"%u")&&!weather_date(md,a,"%m-%d")&&!weather_date(now,0,"%u")){
            const char *days[]={"","一","二","三","四","五","六","日"};
            int index=atoi(wd),offset=a+atoi(now)-1;
            if(index>0&&index<8)snprintf(label,sizeof(label),"%s周%s，%d月%d日",offset>=14?"下下":offset>=7?"下":offset>=0?"本":"上",days[index],atoi(md),atoi(md+3));
        }
    }
    if(wx){
        if(!city||!*city)city=getenv("DB_WEATHER_CITY");
        snprintf(name,sizeof(name),"%s",city?city:"");clean_text_inplace(name);strip_utf8_suffix(name,"市");
        for(const struct forecast_city *p=forecast_places;p->name;p++){
            if(!strcmp(name,p->name)){place=p;break;}
        }
        if(a==b && a>=0 && b<3){
            const char *when=a==0?"今天":a==1?"明天":"后天";
            int rc=db_weather_query(name,when,out,cap);
            if(!rc&&label[0]&&!strstr(out,"暂时查不到")){
                char *pos=strstr(out,when);
                if(pos&&strlen(out)+strlen(label)+4<cap){
                    size_t n=strlen(label);
                    memmove(pos+n+3,pos+6,strlen(pos+6)+1);
                    memcpy(pos,"，",3);memcpy(pos+3,label,n);
                }
            }
            if(!getenv("LX06_WEATHER_CACHE_ONLY")||!rc){if(!place||!strstr(out,"暂时查不到"))return rc;}
            /* A negative cache on the short forecast provider is not a
             * negative forecast. Try the date-specific source once. */
            out[0]=0;
        }
    }
    weather_date(date,a,"%Y-%m-%d");weather_date(until,b,"%Y-%m-%d");
    snprintf(key,sizeof(key),"%s/%s/%s/%s",!wx&&*topic?"topic7":kind,date,until,wx?name:topic);
    long ttl=tool_cache_seconds(wx?"WEATHER_CACHE_SECONDS":"NEWS_CACHE_SECONDS");
    if(!wx && *topic && b==0 && ttl>120)ttl=120;
    int cache_only=wx&&getenv("LX06_WEATHER_CACHE_ONLY");
    int lock=cache_only?-1:wait_query_lock("period",key);
    if(lock==-2){snprintf(out,cap,"相同查询正在进行，请稍后再试。");return 0;}
    if(cache_read_ttl("period",key,ttl,out,cap)){
        if(cache_only)return 1;
        StrBuf result={0};
        if(wx)range_weather(name,place,a,b,&result);
        else archive_news(a,b,topic,&result);
        if(result.buf&&result.len<cap){
            snprintf(out,cap,"%s",result.buf);
            if(!strstr(out,"没有查到"))cache_write_val("period",key,out);
        } else snprintf(out,cap,"暂时未能完成这次查询。");
        sb_free(&result);
        cache_trace(strstr(out,"没有查到")?"未命中":"缓存更新",wx?"天气":"新闻","日期",date,"");
    }else cache_trace("缓存命中",wx?"天气":"新闻","日期",date,"");
    if(lock>=0)close(lock);
    /* Cache the absolute date, never a label relative to a different day. */
    if(label[0]){
        char *pos=strstr(out,date);
        if(pos&&strlen(out)+strlen(label)<cap){
            size_t n=strlen(label);
            memmove(pos+n,pos+10,strlen(pos+10)+1);memcpy(pos,label,n);
            pos=strstr(pos+n,"天气。");
            if(pos&&strlen(pos)>=17 && !memcmp(pos+9,date+8,2)&&!memcmp(pos+11,"日，",6))
                memmove(pos+6,pos+14,strlen(pos+14)+1);
        }
    }
    return 0;
}
