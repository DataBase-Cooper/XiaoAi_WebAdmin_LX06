/* LX06 private assistant store. No shell expansion, no network or model calls.
 * Only an exact, separate rule lookup can produce an action reference. */
#define _GNU_SOURCE
#include <stdlib.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <time.h>
#include <unistd.h>
#include <sys/stat.h>
#include <sys/statvfs.h>
#include <errno.h>
#include "sqlite-api.h"
#ifndef ROOT
#define ROOT "/data/lx06/assistant"
#endif
#define DB ROOT "/memory.db"
#define BUCKETS 6
#define MAX_KEY 96
#define MAX_VAL 240
static sqlite3 *db;
static void fail(void){fprintf(stderr,"memory: unavailable or capacity limit\n");exit(2);}
static void ck(int code){if(code)fail();}
static void sql(const char *q){ck(sqlite3_exec(db,q,NULL,NULL,NULL));}
static sqlite3_stmt *stmt(const char *q){
 sqlite3_stmt *s=NULL; ck(sqlite3_prepare_v2(db,q,-1,&s,NULL));return s;
}
static void num(sqlite3_stmt*s,int i,int n){ck(sqlite3_bind_int(s,i,n));}
static void txt(sqlite3_stmt*s,int i,const char*x){ck(sqlite3_bind_text(s,i,x,-1,TRANSIENT));}
static const char* col(sqlite3_stmt*s,int i){const unsigned char*p=sqlite3_column_text(s,i);return p?(const char*)p:"";}
static int row(sqlite3_stmt*s){int r=sqlite3_step(s);if(r!=ROW&&r!=DONE)fail();return r==ROW;}
static void done(sqlite3_stmt*s){if(row(s))fail();ck(sqlite3_finalize(s));}
static int integer(const char*q){sqlite3_stmt*s=stmt(q);if(!row(s))fail();int n=sqlite3_column_int(s,0);sqlite3_finalize(s);return n;}
static void begin(void){
#ifndef BENCH
 struct statvfs fs;
 if(statvfs(ROOT,&fs)||((uint64_t)fs.f_bavail*fs.f_frsize)<(2*1024*1024+131072))fail();
#endif
 sql("BEGIN IMMEDIATE");
}
static void start(void){
 umask(077);
 struct stat st;
 if(mkdir(ROOT,0700)&&errno!=EEXIST)fail();
 if(lstat(ROOT,&st)||!S_ISDIR(st.st_mode)||st.st_uid!=geteuid()||(st.st_mode&0077))fail();
 if(!lstat(DB,&st)&&(!S_ISREG(st.st_mode)||st.st_nlink!=1||st.st_uid!=geteuid()))fail();
 ck(sqlite3_open_v2(DB,&db,6,NULL));ck(sqlite3_busy_timeout(db,120));
 sql("PRAGMA page_size=4096;PRAGMA cache_size=-256;PRAGMA synchronous=FULL;PRAGMA foreign_keys=ON;PRAGMA secure_delete=ON;");
#ifndef BENCH
 sql("PRAGMA max_page_count=512;");
#endif
 int v=integer("PRAGMA user_version");
 if(v==0){
  begin();
  sql("CREATE TABLE IF NOT EXISTS fact(id INTEGER PRIMARY KEY,k TEXT UNIQUE NOT NULL,v TEXT NOT NULL,modified INTEGER);"
      "CREATE TABLE IF NOT EXISTS gram(g INTEGER,f INTEGER REFERENCES fact ON DELETE CASCADE,PRIMARY KEY(g,f)) WITHOUT ROWID;"
      "CREATE INDEX IF NOT EXISTS gram_f ON gram(f);"
      "CREATE TABLE IF NOT EXISTS rule(k TEXT PRIMARY KEY,v TEXT NOT NULL) WITHOUT ROWID;"
      "CREATE TABLE IF NOT EXISTS draft(owner TEXT PRIMARY KEY,k TEXT,v TEXT,until INTEGER) WITHOUT ROWID;"
      "CREATE TABLE IF NOT EXISTS task(id INTEGER PRIMARY KEY AUTOINCREMENT,label TEXT,due INTEGER,period INTEGER,stage INTEGER DEFAULT 0,retry INTEGER DEFAULT 0,UNIQUE(label,due,period));"
      "CREATE INDEX IF NOT EXISTS next_due ON task(due);PRAGMA user_version=1;COMMIT;");
 }else if(v!=1)fail();
}
static int clean(const char*s,size_t max){
 return *s&&strlen(s)<=max&&!strpbrk(s,"\t\n\r|\\\"")&&strspn(s," ")!=strlen(s);
}
static int prefix(const char*s,const char*p){return !strncmp(s,p,strlen(p));}
static void trim(char *s){
 const char*ends[]={" ","。","，","！","？",".",",","!","?",NULL};
 for(int i=0;ends[i];){size_t n=strlen(s),k=strlen(ends[i]);if(n>=k&&!strcmp(s+n-k,ends[i])){s[n-k]=0;i=0;}else ++i;}
}
static int features(const char*s,uint32_t*g){
 /* Unicode character bigrams, only used for candidate retrieval. */
 uint32_t prev=0;int n=0;
 for(const unsigned char*p=(const unsigned char*)s;*p&&n<MAX_KEY;){
  uint32_t x=*p++;
  if(x>='A'&&x<='Z')x+=32;
  while((*p&192)==128)x=x*257u+*p++;
  if(prev){uint32_t h=(prev*16777619u)^x;int i=0;while(i<n&&g[i]!=h)++i;if(i==n)g[n++]=h;}
  prev=x;
 }
 return n;
}
/* Four isolated pairs for short/shifted phrases plus two 4-character
 * fingerprints. Adjacent grams disambiguate common-prefix collisions. */
static int bucket(uint32_t*g,int n,int i){
 if(n<=BUCKETS)return (int)(g[i]&65535);
 if(i<4)return (int)(g[i*(n-1)/3]&65535);
 int j=(i-3)*(n-2)/3;
 uint32_t h=g[j]*2654435761u+g[j+1]*2246822519u+g[j+2]*3266489917u;
 return 65536+(int)((h^(h>>16))&0x7fffff);
}
static void save(const char*k,const char*v){
 if(!clean(k,MAX_KEY)||!clean(v,MAX_VAL))fail();
 sqlite3_stmt*s=stmt("INSERT OR REPLACE INTO fact(k,v,modified) VALUES(?,?,?)");
 txt(s,1,k);txt(s,2,v);num(s,3,time(NULL));done(s);
 int id=sqlite3_last_insert_rowid(db);
 uint32_t g[MAX_KEY];int count=features(k,g);
 s=stmt("INSERT OR IGNORE INTO gram VALUES(?,?)");
 for(int i=0;i<BUCKETS&&i<count;i++){
  num(s,1,bucket(g,count,i));num(s,2,id);
  if(row(s))fail();
  ck(sqlite3_reset(s));
 }
 sqlite3_finalize(s);
}
static int exact(const char*k,char*v,int rule){
 sqlite3_stmt*s=stmt(rule?"SELECT v FROM rule WHERE k=?":"SELECT v FROM fact WHERE k=?");
 txt(s,1,k);int found=row(s);
 if(found)snprintf(v,MAX_VAL+1,"%s",col(s,0));
 sqlite3_finalize(s);return found;
}
/* At most 12 postings from each of six ranges. Avoid unbounded LIKE and
 * full table scans even when a very common pair occurs in every entry. */
static int near(const char*k,char*v){
 uint32_t query[MAX_KEY],key[MAX_KEY];int n=features(k,query),best=0,tie=0;
 if(!n)return 0;
 sqlite3_stmt*s=stmt("SELECT a.k,a.v FROM (SELECT f FROM gram WHERE g=? ORDER BY f DESC LIMIT 12) q JOIN fact a ON a.id=q.f");
 char chosen[MAX_KEY+1]={0};
 for(int i=0;i<n&&i<BUCKETS;i++){
  num(s,1,bucket(query,n,i));
  while(row(s)){
   const char*name=col(s,0);
   if(!strcmp(chosen,name))continue;
   int m=features(name,key),same=0;
   for(int x=0;x<m;x++)for(int y=0;y<n;y++)if(key[x]==query[y]){++same;break;}
   int score=200*same/(m+n);
   if(same<2||score<60)continue;
   if(score>best){best=score;tie=0;snprintf(chosen,sizeof chosen,"%s",name);snprintf(v,MAX_VAL+1,"%s",col(s,1));}
   else if(score==best)tie=1;
  }
  ck(sqlite3_reset(s));
 }
 sqlite3_finalize(s);return best&&!tie;
}
