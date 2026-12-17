/* Link with the generated tap and --wrap=dlsym. No official SDK loaded. */
#define _GNU_SOURCE
#include "account-mic-frame-v2.h"
#include <errno.h>
#include <fcntl.h>
#include <poll.h>
#include <stdio.h>
#include <stdlib.h>
#include <sys/socket.h>
#include <sys/stat.h>
#include <sys/un.h>
#include <time.h>
#include <unistd.h>
#ifndef TAPDIR
#error fixture must nominate its own temporary directory
#endif
static unsigned checks,calls,native_calls,polls,mode;
static unsigned char expected[640];
static void*expect_context;static const void*expect_input;static void*expect_output;static int*expect_length;
#define CHECK(x) do{checks++;if(!(x)){fprintf(stderr,"tap fixture line %u\n",(unsigned)__LINE__);exit(1);}}while(0)
int xaudio_wrapper_dnn(void*,const void*,int,void*,int*);
static uint64_t ms(void){struct timespec t;CHECK(!clock_gettime(CLOCK_MONOTONIC,&t));return (uint64_t)t.tv_sec*1000+(uint64_t)t.tv_nsec/1000000;}
static int fake_original(void*ctx,const void*input,int n,void*out,int*length){
 calls++;CHECK(ctx==expect_context&&input==expect_input&&n==123&&out==expect_output&&length==expect_length);
 memcpy(out,expected,640);*length=mode==2?639:640;errno=EDOM;return mode==1?-1:0;
}
void *__wrap_dlsym(void*handle,const char*name){
 (void)handle;CHECK(!strcmp(name,"xaudio_wrapper_dnn"));
 union {void*p;int(*f)(void*,const void*,int,void*,int*);}cast;
 cast.f=fake_original;return cast.p;
}
void lx06_native_poll(void){polls++;}
void lx06_native_audio(const void*data,unsigned n){native_calls++;CHECK(n==320&&!memcmp(data,expected,320));}
static int receiver(const char*path){
 int fd=socket(AF_UNIX,SOCK_DGRAM|SOCK_NONBLOCK|SOCK_CLOEXEC,0);CHECK(fd>=0);
 struct sockaddr_un address={.sun_family=AF_UNIX};CHECK(strlen(path)<sizeof(address.sun_path));strcpy(address.sun_path,path);
 CHECK(!bind(fd,(void*)&address,sizeof(address)));return fd;
}
static ssize_t get(int fd,unsigned char*wire,size_t cap){
 struct pollfd p={fd,POLLIN,0};CHECK(poll(&p,1,200)==1);return recv(fd,wire,cap,0);
}
int main(void){
 CHECK(!mkdir(TAPDIR,0700));int v2=receiver(TAPDIR "/account.a2"),legacy=receiver(TAPDIR "/legacy.sock");
 unsigned char input[10]={0},output[640],wire[LXAF_MAX_RECORD];int length=0,context=5;
 for(unsigned i=0;i<640;i++)expected[i]=(unsigned char)(i<320?i*13U+7U:0xfeU);
 expect_context=&context;expect_input=input;expect_output=output;expect_length=&length;
 uint64_t before=ms();errno=EBUSY;
 CHECK(xaudio_wrapper_dnn(&context,input,123,output,&length)==0);CHECK(errno==EDOM);
 uint64_t after=ms();CHECK(length==640&&!memcmp(output,expected,640));
 ssize_t n=get(v2,wire,sizeof(wire));struct lxaf_view view;CHECK(n==376&&!lxaf_decode(wire,(size_t)n,&view));
 CHECK(view.stamp.available_mono_ms>=before&&view.stamp.available_mono_ms<=after);
 CHECK(view.stamp.producer_pid==(uint32_t)getpid()&&view.stamp.producer_birth_ticks>0&&view.stamp.sequence==1);
 CHECK(view.bytes==320&&!memcmp(view.pcm,expected,320));
 n=get(legacy,wire,sizeof(wire));CHECK(n==336&&lxaf_u32(wire)==UINT32_C(0x3141584c));
 CHECK(lxaf_u32(wire+4)==0&&lxaf_u32(wire+8)==16000&&lxaf_u32(wire+12)==320&&!memcmp(wire+16,expected,320));
 mode=1;CHECK(xaudio_wrapper_dnn(&context,input,123,output,&length)==-1&&errno==EDOM);
 mode=2;CHECK(!xaudio_wrapper_dnn(&context,input,123,output,&length)&&errno==EDOM);
 CHECK(recv(v2,wire,sizeof(wire),0)<0&&errno==EAGAIN);CHECK(recv(legacy,wire,sizeof(wire),0)<0&&errno==EAGAIN);
 /* Leave v2 stalled while continuously draining legacy. Independent nonblocking
  * send buffers must keep legacy healthy and preserve original return/errno. */
 mode=0;before=ms();
 for(unsigned i=0;i<200;i++){
  CHECK(!xaudio_wrapper_dnn(&context,input,123,output,&length)&&errno==EDOM);
  n=get(legacy,wire,sizeof(wire));CHECK(n==336&&lxaf_u32(wire+4)==i+1);
 }
 CHECK(ms()-before<2000);CHECK(calls==203&&polls==203&&native_calls==201);
 close(v2);close(legacy);unlink(TAPDIR "/account.a2");unlink(TAPDIR "/legacy.sock");CHECK(!rmdir(TAPDIR));
 printf("{\"passed\":true,\"assertions\":%u,\"sdk_loaded\":false,\"timestamp\":\"post-DNN availability\"}\n",checks);return 0;
}
