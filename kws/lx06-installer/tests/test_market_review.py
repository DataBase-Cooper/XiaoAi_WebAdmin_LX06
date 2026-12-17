"""Compile the Web88 enrollment handlers with fake recording and network workers."""
from pathlib import Path
import subprocess
import tempfile
import unittest

WEB = Path(__file__).resolve().parents[1] / "hooks/webd"
HEAD = r'''
#define _GNU_SOURCE
#include <assert.h>
#include <errno.h>
#include <fcntl.h>
#include <signal.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/file.h>
#include <sys/stat.h>
#include <sys/wait.h>
#include <unistd.h>
#define LX06_SESSION_FILE "./session.owner"
#include "session-epoch.h"
static void ww_kws_gate(int on){assert(on);}
#define WW_REVIEW_TICKS 8
static int64_t now=50000;
static int64_t lk_now_ms(void){return now;}
#define WAKE_LOG_SAMPLE_RATE 16000
static int status;
static char reply[256];
static int write_all(int fd,const void *p,size_t n){return write(fd,p,n)==(ssize_t)n?0:-1;}
#define wake_log_write_all write_all
static void app_http_error(int fd,int code,const char *msg){status=code;snprintf(reply,sizeof reply,"%s",msg);}
static void send_json(int fd,const char *json){app_http_error(fd,200,json);}
#define send_simple(fd,status,desc,type,json,n,h) send_json(fd,json)
static int wake_log_private(int fd,int type,void *ignored){struct stat st;return !fstat(fd,&st)&&S_ISDIR(st.st_mode);}
static void ww_sample_close_fds(int a,int b,int c){}
static const char ww_market_script[]="market",ww_training_script[]="record";
static int ww_sample_worker(const char *script,const char *action,const char *word,const char *file,const char *pass){
  if(!strcmp(script,"record")){
    assert(!strcmp(file,"豆包豆包"));
    unsigned char epoch[LX06_IDLE_EPOCH_BYTES];
    assert(lx06_session_busy() && lx06_idle_epoch_snapshot(epoch)<0);
    int fd=open(action,O_WRONLY);assert(fd>=0);
    int16_t pcm[32000]={0};
    for(int i=0;i<32000;i++) if(i<6300||(!getenv("QUIET") && i>8500)) pcm[i]=(i%2)?3000:-3000;
    assert(!write_all(fd,pcm,sizeof pcm));close(fd);
  }else if(!strcmp(action,"sample")){
    assert(!strcmp(word,"4"));
    if(getenv("SWITCH"))return 15;
    assert(!link(file,"posted"));
  }else assert(!strcmp(action,"check"));
  return 0;
}
'''
TEST = r'''
#define ID "0123456789abcdef0123456789abcdef"
#define COOKIE "webd=one"
#define QUERY "id=" ID
static void poll_state(const char *wanted){
  for(int i=0;i<200;i++){
    h_oww_training_state(-1,QUERY,COOKIE,WW_STATUS);
    if(strstr(reply,wanted))return;
    usleep(10000);
  }
  fprintf(stderr,"state %d %s expected %s\n",status,reply,wanted);abort();
}
static void start(void){
  unsigned char epoch[LX06_IDLE_EPOCH_BYTES];
  assert(!lx06_idle_epoch_snapshot(epoch));
  h_oww_training_sample(-1,"model=4&" QUERY,COOKIE,"豆包豆包");
  assert(status==200);
  poll_state("review");
  assert(!lx06_session_busy() && lx06_idle_epoch_take(epoch)<0 && errno==ESTALE);
  assert(access("posted",F_OK));
}
static void listen_clip(void){
  int fd=open("clip",O_RDWR|O_CREAT|O_TRUNC,0600);assert(fd>=0);
  h_oww_training_state(fd,QUERY,COOKIE,WW_LISTEN);
  assert(lseek(fd,0,SEEK_SET)==0);
  char buf[65536]={0};
  ssize_t n=read(fd,buf,sizeof buf);close(fd);
  char *body=strstr(buf,"\r\n\r\n");assert(body&&strstr(buf,"no-store"));body+=4;
  assert(n-(body-buf)==64044&&!memcmp(body,"RIFF",4));
  unsigned char raw[64044];
  fd=open(WW_TRAIN_WAV,O_RDONLY);assert(fd>=0);
  assert(read(fd,raw,sizeof raw)==sizeof raw&&!memcmp(raw,body,sizeof raw));
  assert(raw[44]||raw[45]);close(fd);
}
/* Same timing message as the guard after it has locked out KWS. */
static void play(int seq, int ms, int protected){
  int pair[2];assert(!socketpair(AF_UNIX,SOCK_STREAM,0,pair));
  ww_play_seq=seq;ww_play_socket=pair[0];
  if(protected)assert(write(pair[1],&now,sizeof now)==sizeof now);
  close(pair[1]);now+=ms;
}
static void full_preview(void){
  h_oww_training_state(-1,QUERY,COOKIE,WW_SUBMIT);assert(status==409);
  play(1,2000,0);
  h_oww_training_state(-1,QUERY "&seq=1",COOKIE,WW_FINISH);assert(status==409);
  play(2,8000,1);
  h_oww_training_state(-1,QUERY "&seq=2",COOKIE,WW_FINISH);assert(status==409);
  play(3,100,1);
  h_oww_training_state(-1,QUERY "&seq=3",COOKIE,WW_FINISH);assert(status==409);
  h_oww_training_state(-1,QUERY,COOKIE,WW_SUBMIT);assert(status==409);
  play(4,800,1);
  h_oww_training_state(-1,QUERY "&seq=4",COOKIE,WW_STOP);assert(status==200);
  now+=5000;
  h_oww_training_state(-1,QUERY,COOKIE,WW_SUBMIT);assert(status==409);
  play(5,1200,1);
  h_oww_training_state(-1,QUERY "&seq=4",COOKIE,WW_FINISH);assert(status==409);
  h_oww_training_state(-1,QUERY "&seq=5","webd=other",WW_FINISH);assert(status==404);
  h_oww_training_state(-1,QUERY "&seq=5",COOKIE,WW_FINISH);assert(status==200);
  assert(ww_review_completed);
}
static void finished(void){
  int st;assert(wait(&st)>0&&WIFEXITED(st)&&!WEXITSTATUS(st));
  assert(access(WW_TRAIN_WAV,F_OK));
}
int main(void){
  assert(ww_prompt_valid("你好小智") && ww_prompt_valid("Hey Siri"));
  assert(!ww_prompt_valid("") && !ww_prompt_valid("$(cmd)") && !ww_prompt_valid("000"));
  int busy=lx06_session_take_idle();assert(busy>=0);
  h_oww_training_sample(-1,"model=4&" QUERY,COOKIE,"豆包豆包");
  finished();h_oww_training_state(-1,QUERY,COOKIE,WW_STATUS);assert(status==429);
  close(busy);
  start();
  h_oww_training_state(-1,QUERY,"webd=other",WW_LISTEN);assert(status==404);
  h_oww_training_state(-1,QUERY,COOKIE,WW_SUBMIT);assert(status==409);
  listen_clip();listen_clip();assert(access("posted",F_OK));
  h_oww_training_state(-1,QUERY,COOKIE,WW_SUBMIT);assert(status==409);
  h_oww_training_state(-1,QUERY,COOKIE,WW_CANCEL);assert(status==200);
  finished();poll_state("cancelled");assert(access("posted",F_OK));
  start();listen_clip();finished();assert(access("posted",F_OK));
  h_oww_training_state(-1,QUERY,COOKIE,WW_SUBMIT);assert(status==409);
  setenv("QUIET","1",1);h_oww_training_sample(-1,"model=4&" QUERY,COOKIE,"豆包豆包");
  finished();h_oww_training_state(-1,QUERY,COOKIE,WW_STATUS);assert(status==422);unsetenv("QUIET");
  setenv("SWITCH","1",1);start();listen_clip();full_preview();
  h_oww_training_state(-1,QUERY,COOKIE,WW_SUBMIT);finished();
  h_oww_training_state(-1,QUERY,COOKIE,WW_STATUS);assert(status==403&&access("posted",F_OK));
  unsetenv("SWITCH");start();listen_clip();full_preview();
  h_oww_training_state(-1,QUERY,"webd=other",WW_SUBMIT);assert(status==404);
  h_oww_training_state(-1,QUERY,COOKIE,WW_SUBMIT);assert(status==200);
  h_oww_training_state(-1,QUERY,COOKIE,WW_SUBMIT);assert(status==409);
  finished();poll_state("saved");assert(!access("posted",F_OK));return 0;
}
'''

class Review(unittest.TestCase):
    def test_enrollment(self):
        code=(WEB/"wake-training-api.inc").read_text().split("static void h_market")[0]
        code=code.split("#include <openssl/sha.h>")[0].replace("/tmp/","./")
        logs=(WEB/"wake-log-api.inc").read_text()
        wav=(WEB.parent/"xiaoai/wake-log.h").read_text()
        audio=wav[wav.index("static inline void ww_log_put_le"):wav.index("enum wake_log_word")]
        audio+=logs[logs.index("static int ww_log_copy_pcm"):logs.index("static void h_oww_wake_audio")]
        webd=(WEB/"webd.c").read_text()
        session=webd[webd.index("static int sess_token_from_cookie"):webd.index("static int sess_ok(")]
        with tempfile.TemporaryDirectory() as d:
            subprocess.run(["cc","-std=c11","-Wall","-Werror","-Wno-unused-function","-I",WEB.parent/"xiaoai","-x","c","-","-o","review"],
                           cwd=d,input=HEAD+session+audio+code+TEST,text=True,check=True)
            subprocess.run(["./review"],cwd=d,check=True,timeout=10)

if __name__=="__main__":
    unittest.main()
