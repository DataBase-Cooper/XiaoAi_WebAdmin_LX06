/* Offline contract fixture: compile the actual broker parser, never run its
 * original main, snapshot client, worker, SDK, listener or network functions.
 * The same parser gate is linked into the synthetic launch target, so a loose
 * fake broker cannot silently accept an invalid supervisor argument vector. */
#ifndef NAS_BROKER_SOURCE
#define NAS_BROKER_SOURCE "../../runtime/model-adapter/experiments/native-tts-broker.c"
#endif
#define main nas_unexecuted_actual_broker_main
#include NAS_BROKER_SOURCE
#undef main

int nas_broker_options_contract(int argc,char**argv){
 struct options parsed;return options_read(argc,argv,&parsed);
}

#ifndef NAS_BROKER_CLI_LIBRARY
static unsigned assertions;
static void require(int passed){if(!passed)exit(90);assertions++;}
int main(void){
 char*args[]={"broker","--serve","--socket","/tmp/synthetic.sock","--worker","/tmp/synthetic-worker",
  "--snapshot-client","/tmp/synthetic-client","--sdk","/tmp/synthetic-sdk","--mico-pid","123",NULL};
 struct options parsed;require(!options_read(12,args,&parsed));
 require(parsed.op==0&&parsed.mico==123U&&!strcmp(parsed.socket,args[3])&&!strcmp(parsed.worker,args[5])&&
  !strcmp(parsed.snapshot_client,args[7])&&!strcmp(parsed.sdk,args[9]));
 args[10]="--mico";require(options_read(12,args,&parsed)!=0);args[10]="--mico-pid";
 args[11]="1";require(options_read(12,args,&parsed)!=0);
 args[11]="2147483648";require(options_read(12,args,&parsed)!=0);
 args[11]="0x123";require(options_read(12,args,&parsed)!=0);args[11]="123";
 require(options_read(11,args,&parsed)!=0);
 char*duplicate[]={"broker","--serve","--socket","/tmp/a","--worker","/tmp/b","--snapshot-client","/tmp/c",
  "--sdk","/tmp/d","--mico-pid","123","--mico-pid","124",NULL};
 require(options_read(14,duplicate,&parsed)!=0);
 duplicate[12]="--generation";require(options_read(14,duplicate,&parsed)!=0);
 char*request[]={"broker","--request","--socket","/tmp/a",NULL};
 require(!options_read(4,request,&parsed)&&parsed.op==NTTS_REQUEST);
 printf("{\"passed\":true,\"assertions\":%u,\"actual_broker_options_read\":true,\"broker_main_executed\":false}\n",assertions);
 return 0;
}
#endif
