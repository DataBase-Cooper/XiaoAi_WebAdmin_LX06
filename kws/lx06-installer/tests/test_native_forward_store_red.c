/* Offline integration RED: production callbacks + actual standalone store.
 * The private store directory is a proposed binding, NOT yet a production
 * configuration path. Registry lookup is a fixture, not authoritative state.
 * No device or production paths are accessed. */
#define _GNU_SOURCE
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#include <sys/wait.h>
#include <sys/stat.h>
#include <fcntl.h>
#include <pthread.h>
#include "../hooks/xiaoai/official-forward-store.h"
static char sw[1024], ev[1024], req[1024], session[1024];
#define LX06_OFFICIAL_FILE sw
#define LX06_NATIVE_EVENT ev
#define LX06_NATIVE_REQUEST req
#define LX06_SESSION_FILE session
#include "../hooks/xiaoai/native-wake-bridge.c"
static int wakes, uploads;
static void stock(void *c,unsigned e,float a){(void)c;(void)a;if(e==1)wakes++;}
static void wuw(unsigned f,const void *p,int n,unsigned o,void *x){(void)f;(void)p;(void)n;(void)o;(void)x;uploads++;}
static int lookup(void *ctx,const char *name){return *(int *)ctx && !strcmp(name,"fixture.sh");}
static int put(const char *p,const char *s){FILE *f=fopen(p,"w");if(!f)return -1;int ok=fputs(s,f)>=0;if(fclose(f))ok=0;return ok?0:-1;}
static void fire(void){unsigned char pcm[320]={0};forward_wake(NULL,1,0);forward_wuw(1,pcm,sizeof(pcm),0,NULL);}
static int result(const char *label,int w,int u){int ok=wakes==w&&uploads==u;printf("%s: %s stock=%d/%d expected=%d/%d\n",label,ok?"PASS":"RED",wakes,uploads,w,u);return !ok;}
struct worker { int ready,go; };
static void *wait_and_fire(void *arg){struct worker *w=arg;char c='x';if(write(w->ready,&c,1)!=1 || read(w->go,&c,1)!=1)return (void *)1;fire();return NULL;}
int main(int argc,char **argv){
 if(argc!=2 || strlen(argv[1])>850)return 2;
 char dir[1024];snprintf(dir,sizeof(dir),"%s/native-store-red-XXXXXX",argv[1]);if(!mkdtemp(dir)){perror("mkdtemp");return 2;}
 snprintf(sw,sizeof(sw),"%s/switch",dir);snprintf(ev,sizeof(ev),"%s/event",dir);snprintf(req,sizeof(req),"%s/request",dir);snprintf(session,sizeof(session),"%s/session",dir);
 int d=open(dir,O_RDONLY|O_DIRECTORY|O_CLOEXEC);if(d<0||put(sw,"1"))return 2;
 callback=stock;upload_wuw=wuw;int enabled=1,fail=0;
 fire();fail+=result("default official control",1,1);
 if(of_store_select(d,"fixture.sh",lookup,&enabled))return 2;
 enabled=0; /* selected while installed, then unavailable at dispatch */
 wakes=uploads=0;fire();fail+=result("unavailable selection, no fallback",0,0);
 if(put(sw,"0"))return 2;wakes=uploads=0;fire();fail+=result("disabled wake control",0,0);
 if(put(sw,"1")||of_store_select(d,"official",lookup,&enabled))return 2;
 /* Start callback worker before a separate process changes selection; release
  * callback only after writer completion. Real store writer and callback run
  * in different execution contexts; no scheduling guesses or sleeps. */
 int ready[2],go[2],start[2];if(pipe(ready)||pipe(go)||pipe(start))return 2;
 pid_t p=fork();if(p<0)return 2;
 if(!p){char signal;int valid=1;if(read(start[0],&signal,1)!=1)_exit(4);_exit(of_store_select(d,"fixture.sh",lookup,&valid)?3:0);}
 struct worker w={ready[1],go[0]};pthread_t t;if(pthread_create(&t,NULL,wait_and_fire,&w))return 2;
 char c;if(read(ready[0],&c,1)!=1||write(start[1],"x",1)!=1)return 2;
 int status;if(waitpid(p,&status,0)!=p||!WIFEXITED(status)||WEXITSTATUS(status))return 2;
 char selection[65];if(of_store_read(d,selection)||strcmp(selection,"fixture.sh"))return 2;
 wakes=uploads=0;if(write(go[1],"x",1)!=1)return 2;void *ret;if(pthread_join(t,&ret)||ret)return 2;
 fail+=result("concurrent writer completed before wake: no stock fallback",0,0);
 close(ready[0]);close(ready[1]);close(go[0]);close(go[1]);close(start[0]);close(start[1]);
 unlinkat(d,"official-forward",0);close(d);unlink(sw);unlink(ev);unlink(req);unlink(session);rmdir(dir);
 return fail?1:0;
}
