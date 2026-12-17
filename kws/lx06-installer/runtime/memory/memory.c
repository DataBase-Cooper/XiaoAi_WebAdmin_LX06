#include "store.h"
#include <stdarg.h>
static int now;
static int equal(const char*a,const char*b){return !strcmp(a,b);}
static void reply(const char*fmt,...){
 va_list args;va_start(args,fmt);vprintf(fmt,args);va_end(args);putchar('\n');
}
static const char*safe(const char*v){
 const char*actions[]={"帮我冲一下厕所","冲一下厕所","冲厕所","帮我冲厕所","打开客厅大灯","关闭客厅大灯","打开卧室灯","关闭卧室灯","打开客厅风扇","关闭客厅风扇",NULL};
 for(int i=0;actions[i];i++)if(equal(v,actions[i]))return actions[i];
 return NULL;
}
static int allowed_key(const char*s){
 const char*reserved[]={"取消","停止","退出","闭嘴","播放","上一个","下一个","不要","不用","别","不想","不许","提醒","确认","记住","忘记","如果","假如","定时","叫醒","闹钟","开门","解锁","门禁","开灯","关灯","运行","打开","关闭","小爱同学","小智小智","你好小智","豆包豆包","你好管家","新闻","天气","搜索","讲故事","请问","翻译","吗","说","为什么","怎么","一下","；","，","。","？",NULL};
 if(!clean(s,60)||strlen(s)<6||strpbrk(s," ,;!?./$(){}[]@-"))return 0;
 for(int i=0;reserved[i];i++)if(strstr(s,reserved[i]))return 0;
 return 1;
}
/* No free-form substitutions. Only the room is variable, never the operation. */
#define ROOM_KEY "哪个房间太暗了"
#define ROOM_ACTION "打开这个房间的灯"
static int valid_rule(const char *k,const char *v){
 if(equal(k,ROOM_KEY))return equal(v,ROOM_ACTION);
 return allowed_key(k)&&safe(v);
}
static const char *dark_room(const char *s){
 static const char *rooms[]={"厨房","客厅","餐厅","主卧","次卧","卧室","主卧室","次卧室","书房","卫生间","洗手间","厕所","浴室","阳台","门厅","玄关","走廊","过道","儿童房","老人房","客房","衣帽间","储物间","茶室","影音室","车库","地下室","厨房间","餐厅区","露台","花园",NULL};
 const char *suffix=strstr(s,"太暗了");
 if(!suffix||!equal(suffix,"太暗了"))return NULL;
 size_t len=(size_t)(suffix-s);
 if(!len||equal(s,"这里太暗了")||equal(s,"这个房间太暗了")||
    equal(s,"当前房间太暗了")||equal(s,"这儿太暗了"))return "当前房间";
 for(int i=0;rooms[i];i++)
  if(strlen(rooms[i])==len&&!memcmp(rooms[i],s,len))return rooms[i];
 return NULL;
}
static void teach(const char*owner,char*s){
 /* Supersede the previous draft even if this instruction is rejected. */
 begin();
 sqlite3_stmt *drop=stmt("DELETE FROM draft WHERE owner=?");
 txt(drop,1,owner);done(drop);
 sql("COMMIT");
 char*sep=strstr(s,"你就");
 if(!sep)sep=strstr(s,"你久");
 if(!sep)sep=strstr(s,"就");
 if(!sep){puts("请说，下次我再说某个口令，你就执行某个动作。");return;}
 char*v=sep+(prefix(sep,"你")?6:3);*sep=0;trim(s);
 if(equal(s,ROOM_KEY)||equal(s,"某个房间太暗了")||equal(s,"哪个屋太暗了")){
  s=ROOM_KEY;
  const char *act=prefix(v,"帮我")?v+6:v;
  if(equal(act,"把这个房间的灯打开")||equal(act,"把这个房间灯打开")||
     equal(act,"把那个房间的灯打开")||equal(act,"打开那个房间的灯")||
     equal(act,"打开这个房间的灯")||equal(act,"把该房间的灯打开")||
     equal(act,"打开该房间的灯"))v=ROOM_ACTION;
 }
 /* Xiaomi ASR sometimes transcribes 冲 as 充. Normalize this one
  * complete action only in the draft, then read it back for confirmation. */
 if(equal(v,"帮我充一下厕所"))v="帮我冲一下厕所";
 if(equal(v,"充一下厕所"))v="冲一下厕所";
 if(!valid_rule(s,v)){puts("这个口令或动作不支持学习。");return;}
 begin();
 sqlite3_stmt*q=stmt("INSERT OR REPLACE INTO draft VALUES(?,?,?,?)");
 txt(q,1,owner);txt(q,2,s);txt(q,3,v);num(q,4,now+60);done(q);sql("COMMIT");
 if(equal(s,ROOM_KEY))puts("说房间名加太暗了，就打开该房间的灯。没说房间时用默认房间，请说确认学习。");
 else reply("说%s就%s，请说确认学习。",s,v);
}
static void confirm(const char*owner,int yes){
 begin();
 sqlite3_stmt*s=stmt("SELECT k,v FROM draft WHERE owner=? AND until BETWEEN ? AND ?");
 txt(s,1,owner);num(s,2,now);num(s,3,now+60);
 char k[64]={0},v[128]={0};
 if(row(s)){snprintf(k,sizeof k,"%s",col(s,0));snprintf(v,sizeof v,"%s",col(s,1));}
 sqlite3_finalize(s);
 int ok=yes&&valid_rule(k,v);
 if(ok){
  s=stmt("INSERT OR REPLACE INTO rule VALUES(?,?)");txt(s,1,k);txt(s,2,v);done(s);
 }
 s=stmt("DELETE FROM draft WHERE owner=?");txt(s,1,owner);done(s);sql("COMMIT");
 puts(!yes?"已取消学习。":ok?"记住了。":"没有待确认的口令。");
}
static int number(const char**pp){
 const char*p=*pp;
 if(*p>='0'&&*p<='9'){int x=0;while(*p>='0'&&*p<='9'){x=x*10+*p++-'0';if(x>999)return -1;}*pp=p;return x;}
 const char*d[]={"零","一","二","三","四","五","六","七","八","九","两"};
 int v=-1;
 for(int i=0;i<11;i++)if(prefix(p,d[i])){v=i==10?2:i;p+=3;break;}
 if(prefix(p,"十")){v=10*(v<0?1:v);p+=3;for(int i=1;i<10;i++)if(prefix(p,d[i])){v+=i;p+=3;break;}}
 else if(v==0)for(int i=1;i<10;i++)if(prefix(p,d[i])){v=i;p+=3;break;}
 *pp=p;return v;
}
static int take(const char**p,const char*literal){
 if(!prefix(*p,literal))return 0;
 *p+=strlen(literal);return 1;
}
static int schedule(const char*s,int*period){
 *period=0;
 const char*p=s;
 int n=number(&p);
 if(n>0){
  int unit=take(&p,"分钟后")?60:take(&p,"小时后")?3600:take(&p,"天后")?86400:0;
  if(unit&&!*p&&n<=(INT32_MAX-now)/unit)return now+n*unit;
 }
 p=s;
 time_t t=now;struct tm tm;
 if(!localtime_r(&t,&tm))return 0;
 int add=0,next=0;
 if(take(&p,"每天"))*period=86400;
 else if(take(&p,"每周")||(next=take(&p,"下周"))){
  int day=take(&p,"日")||take(&p,"天")?7:number(&p);
  if(day<1||day>7)return 0;
  add=day-(tm.tm_wday?tm.tm_wday:7);
  if(next)add+=7;else{*period=604800;if(add<0)add+=7;}
 }else if(take(&p,"明天"))add=1;
 else if(take(&p,"后天"))add=2;
 else take(&p,"今天");
 int pm=take(&p,"晚上")||take(&p,"下午");
 int am=!pm&&(take(&p,"早上")||take(&p,"上午"));
 int h=number(&p);if(h<0||h>=24||((am||pm)&&h>12))return 0;
 if(pm&&h<12)h+=12;
 if(am&&h==12)h=0;
 int m=0;
 if(take(&p,"点")){
  if(take(&p,"半"))m=30;
  else if(*p){m=number(&p);take(&p,"分");}
 }else if(take(&p,":")||take(&p,"："))m=number(&p);
 else return 0;
 if(*p||m<0||m>59)return 0;
 tm.tm_mday+=add;tm.tm_hour=h;tm.tm_min=m;tm.tm_sec=0;
 t=mktime(&tm);if(t<0)return 0;
 if(t<=now&&*period&&t<INT32_MAX-*period)t+=*period;
 return t>now?(int)t:0;
}
static void reminder(char*text,char*at){
 *at=0;char*label=at+strlen("提醒我");
 int period=0,due=schedule(text,&period);
 if(!due||!clean(label,90)||strstr(label,"提醒")||strpbrk(label,",;")||strstr(label,"，")||strstr(label,"然后")){
  puts("没有设置，请单独说出明确的日期、时间和事项。");return;
 }
 begin();
 sqlite3_stmt*s=stmt("SELECT id FROM task WHERE label=? AND period=? AND due BETWEEN ? AND ?");
 txt(s,1,label);num(s,2,period);num(s,3,due-30);num(s,4,due+30);
 int exists=row(s);sqlite3_finalize(s);
 if(!exists){
  if(integer("SELECT count(*) FROM task")>=64){sql("ROLLBACK");puts("提醒已满，请先删除旧提醒。");return;}
  s=stmt("INSERT INTO task(label,due,period) VALUES(?,?,?)");txt(s,1,label);num(s,2,due);num(s,3,period);done(s);
 }
 sql("COMMIT");
 reply("%s%s提醒你%s。",exists?"已设置过，":"好的，",text,label);
}
static void cancel(const char*label){
 begin();
 sqlite3_stmt*s=stmt("DELETE FROM task WHERE label=?");txt(s,1,label);done(s);
 int n=sqlite3_changes(db);sql(n==1?"COMMIT":"ROLLBACK");
 puts(n==1?"已取消这项提醒。":n?"有多个同名提醒，未取消。":"没找到这项提醒。");
}
static void tasks(void){
 sqlite3_stmt*s=stmt("SELECT due,label,period FROM task ORDER BY due LIMIT 3");
 int n=0;while(row(s)){
  time_t t=sqlite3_column_int(s,0);struct tm tm;localtime_r(&t,&tm);
  int every=sqlite3_column_int(s,2);
  printf("%s%d月%d日%d点%02d分%s。",every==86400?"每天，下次":every?"每周，下次":"",tm.tm_mon+1,tm.tm_mday,tm.tm_hour,tm.tm_min,col(s,1));n++;
 }
 sqlite3_finalize(s);puts(n?"":"没有待办提醒。");
}
static int tick(int details){
 if(now<1700000000)return 1;
 if(integer("SELECT coalesce(min(max(due,stage)),2147483647) FROM task")>now)return 1;
 begin();
 sqlite3_stmt*s=stmt("SELECT id,due,stage,label FROM task WHERE due<=?1 AND stage<=?1 ORDER BY due LIMIT 1");num(s,1,now);
 if(!row(s)){sqlite3_finalize(s);sql("ROLLBACK");return 1;}
 int id=sqlite3_column_int(s,0),at=sqlite3_column_int(s,1),lease=sqlite3_column_int(s,2);
 char label[91]={0};
 if(details&&clean(col(s,3),90))snprintf(label,sizeof label,"%s",col(s,3));
 sqlite3_finalize(s);
 if(lease>now){sql("ROLLBACK");return 1;}
 s=stmt("UPDATE task SET stage=? WHERE id=?");num(s,1,now+45);num(s,2,id);done(s);sql("COMMIT");
 if(*label&&now-at<=900)printf("%d %d 提醒你，%s。\n",id,now+45,label);
 else printf("%d %d %s\n",id,now+45,now-at>900?"你有错过的提醒，请查看个人提醒。":"你有一项个人提醒。");
 return 0;
}
static void finish(int id,int lease,int success){
 begin();
 sqlite3_stmt*s=stmt("SELECT due,period FROM task WHERE id=? AND stage=?");num(s,1,id);num(s,2,lease);
 if(!row(s)){sqlite3_finalize(s);sql("ROLLBACK");return;}
 int at=sqlite3_column_int(s,0),period=sqlite3_column_int(s,1);sqlite3_finalize(s);
 if(success&&period){
  long long next=(long long)at+((now-at)/period+1LL)*period;
  if(next>INT32_MAX)fail();
  s=stmt("UPDATE task SET due=?,stage=0,retry=0 WHERE id=?");num(s,1,next);num(s,2,id);
 }else if(success){s=stmt("DELETE FROM task WHERE id=?");num(s,1,id);}
 else{s=stmt("UPDATE task SET stage=?,retry=retry+1 WHERE id=?");num(s,1,now+60);num(s,2,id);}
 done(s);sql("COMMIT");
}
static void forget(const char*k){
 begin();
 sqlite3_stmt*s=stmt("DELETE FROM fact WHERE k=?");txt(s,1,k);done(s);int n=sqlite3_changes(db);
 s=stmt("DELETE FROM rule WHERE k=?");txt(s,1,k);done(s);n+=sqlite3_changes(db);
 s=stmt("DELETE FROM draft WHERE k=?");txt(s,1,k);done(s);sql("COMMIT");
 puts(n?"已经忘记了。":"没有这条记忆。");
}
static int valid_fact(const char *s,const char *v){
 return clean(s,MAX_KEY)&&clean(v,MAX_VAL)&&!strstr(s,"密码")&&!strstr(s,"验证码")&&!strstr(s,"密钥")&&!strstr(s,"银行卡");
}
static void remember(char*s){
 if(prefix(s,"，"))s+=3;else if(*s==',')s++;
 char*sep=strstr(s,"就是");if(!sep)sep=strstr(s,"是");
 if(!sep)sep=strstr(s,"叫");
 if(!sep&&prefix(s,"我喜欢"))sep=s+3;
 char*v;
 if(sep&&prefix(sep,"喜欢")){v=sep+6;s="我喜欢";}
 else if(sep){v=sep+(prefix(sep,"就是")?6:3);*sep=0;}
 else{puts("请说，记住，某某是什么。");return;}
 if(prefix(s,"我说的"))s+=9;
 if(!valid_fact(s,v)){
  puts("这条资料不能保存。");return;
 }
 begin();
 if(integer("PRAGMA page_count")-integer("PRAGMA freelist_count")>=464){sql("ROLLBACK");puts("记忆空间不足，请先删除旧资料。");return;}
 save(s,v);sql("COMMIT");puts("记住了。");
}
static int lookup(char*k,int explicit,int probe){
 if(explicit){
  while(*k==','||*k==' '||prefix(k,"，"))k+=prefix(k,"，")?3:1;
 }
 char v[MAX_VAL+1];
 const char*tail[]={"叫什么名字","叫什么","是什么","是哪里","是哪儿","在哪儿","在哪里","是哪","呢","吗",NULL};
 for(int i=0;tail[i];i++){
  size_t n=strlen(k),m=strlen(tail[i]);
  if(n>m&&!strcmp(k+n-m,tail[i])){k[n-m]=0;explicit=1;break;}
 }
 if(prefix(k,"我说的"))k+=9;
 if(equal(k,"我喜欢什么"))k="我喜欢";
 if(!clean(k,MAX_KEY))return 1;
 if(exact(k,v,0)){
  if(!probe)puts(v);
  return 0;
 }
 if(explicit&&near(k,v)){
  if(!probe)reply("可能是%s。",v);
  return 0;
 }
 return 1;
}
static int voice(char*text,const char*owner,int probe){
 char v[MAX_VAL+1];
 if(!clean(text,420)||!clean(owner,48))return 1;
 int question=strchr(text,'?')||strstr(text,"？");
 trim(text);if(!*text)return 1;
 const char*p=text;
 if(take(&p,"下次我再说")||take(&p,"以后我再说")||take(&p,"下次我说")||take(&p,"以后我说")){
  if(!probe){
   if(question)confirm(owner,0);
   else teach(owner,(char*)p);
  }
  return 0;
 }
 if(equal(p,"确认学习")||equal(p,"取消学习")){
  if(!probe)confirm(owner,!question&&equal(p,"确认学习"));return 0;
 }
 if(take(&p,"请记住")||take(&p,"帮我记住")||take(&p,"记住")){
  if(!probe)remember((char*)p);return 0;
 }
 if(take(&p,"忘记")||take(&p,"删除记忆")){
  if(!probe)forget(p);return 0;
 }
 if(take(&p,"查询记忆")||take(&p,"你还记得")||take(&p,"你记得")){
  if(!probe&&lookup((char*)p,1,0))puts("没找到确定的记忆。");return 0;
 }
 if(equal(text,"查看个人提醒")||equal(text,"有哪些个人提醒")||equal(text,"查询个人提醒")){
  if(!probe)tasks();return 0;
 }
 if(take(&p,"取消个人提醒")){
  if(!probe)cancel(p);return 0;
 }
 int personal=take(&p,"个人提醒")||take(&p,"设置个人提醒");
 if(prefix(p,"，"))p+=3;
 char*at=strstr(p,"提醒我");
 if(at&&(personal||strstr(at,"吃药")||strstr(at,"看病")||strstr(at,"复诊")||strstr(at,"复查"))&&!strstr(text,"小爱")&&!strstr(text,"闹钟")){
  if(!probe)reminder((char*)p,at);return 0;
 }
 if(!question&&allowed_key(text)&&exact(text,v,1)&&safe(v)){
  if(!probe)reply("EXEC|%s",v);
  return 0;
 }
 const char *room=question?NULL:dark_room(text);
 if(room&&exact(ROOM_KEY,v,1)&&equal(v,ROOM_ACTION)){
  if(!probe)reply("LIGHT|%s",room);
  return 0;
 }
 if(prefix(text,"不要")||prefix(text,"不用")||prefix(text,"翻译")||prefix(text,"如果")||prefix(text,"播放")||strstr(text,"搜索"))return 1;
 return lookup(text,0,probe);
}
#include "manager.h"
int main(int argc,char**argv){
 if(argc<2)return 2;
 setenv("TZ","CST-8",1);tzset();now=(int)time(NULL);
#ifdef TEST_CLOCK
 if(getenv("TEST_NOW"))now=atoi(getenv("TEST_NOW"));
#endif
 start();int r=0;
 if(argc==5&&equal(argv[1],"web"))r=manage(argv[2],(struct prefs){equal(argv[3],"true"),equal(argv[4],"true")});
 else if(argc==4&&(equal(argv[1],"run")||equal(argv[1],"match")))r=voice(argv[3],argv[2],equal(argv[1],"match"));
 else if(argc==2&&equal(argv[1],"tick"))r=tick(0);
 else if(argc==2&&equal(argv[1],"tick-detail"))r=tick(1);
 else if(argc==5&&equal(argv[1],"finish"))finish(atoi(argv[2]),atoi(argv[3]),equal(argv[4],"ok"));
 else if(argc==2&&equal(argv[1],"stats"))printf("facts=%d rules=%d tasks=%d bytes=%d\n",integer("SELECT count(*) FROM fact"),integer("SELECT count(*) FROM rule"),integer("SELECT count(*) FROM task"),integer("PRAGMA page_count")*4096);
 else r=2;
 sqlite3_close(db);return r;
}
