#include "store.h"
static double ms(void){struct timespec t;clock_gettime(CLOCK_MONOTONIC,&t);return t.tv_sec*1e3+t.tv_nsec/1e6;}
static int cmp(const void*a,const void*b){return (*(double*)a>*(double*)b)-(*(double*)a<*(double*)b);}
static void key(char*k,int id,int alt){
 snprintf(k,96,"我的%08x%s地址",id*2654435761u,alt?"复诊":"复查");
}
int main(int argc,char**argv){
 if(argc!=3||(!prefix(ROOT,"/tmp/")&&!prefix(ROOT,"/data/local-memory-test-")))return 2;
 int count=atoi(argv[1]),len=atoi(argv[2]);
 if(count<100||count>30000||len<16||len>MAX_VAL)return 2;
 start();
 char k[128],v[MAX_VAL+1];
 int old=integer("SELECT count(*) FROM fact");
 if(!old){
 for(int i=1;i<=count;i++){
  if(i%100==1)begin();
  key(k,i,0);snprintf(v,sizeof v,"复诊地点%08d",i);
  while((int)strlen(v)+3<=len)strcat(v,"路");
  save(k,v);if(i%100==0)sql("COMMIT");
 }
 }
 struct stat st;if(stat(DB,&st))fail();
 printf("N=%d value=%d bytes=%lld plan=",count,len,(long long)st.st_size);
 sqlite3_stmt*plan=stmt("EXPLAIN QUERY PLAN SELECT a.k,a.v FROM (SELECT f FROM gram WHERE g=? ORDER BY f DESC LIMIT 12) q JOIN fact a ON a.id=q.f");
 while(row(plan))printf("%s ",col(plan,3));sqlite3_finalize(plan);puts("");
 for(int mode=0;mode<5;mode++){
  int runs=mode==4?80:400,correct=0;double times[400];
  for(int j=0;j<runs;j++){
   int id=1+((j*65537+271)%count);
   key(k,id,mode==1||mode==4);
   if(mode==2)strcpy(k,"我想查询很久以前的行程安排");
   if(mode==3)strcpy(k,"我的复查地址");
   double before=ms();
   if(mode==4){sqlite3_close(db);start();}
   int ok=exact(k,v,0)||near(k,v);
   times[j]=ms()-before;
   if((mode==2||mode==3)?!ok:ok&&atoi(v+12)==id)correct++;
  }
  qsort(times,runs,sizeof(double),cmp);
  printf("%s hits=%d/%d p50=%.3f p95=%.3f p99=%.3f ms\n",((char*[]){"exact","fuzzy","unrelated","common","reopen-fuzzy"})[mode],correct,runs,times[runs/2],times[runs*95/100],times[runs*99/100]);
 }
 sqlite3_close(db);
}
