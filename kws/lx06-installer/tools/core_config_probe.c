/* Read-only configuration parser probe. Compile the ACTUAL main.c configure
 * and number functions; link-section GC removes the unused audio controller.
 * No lease/ownership bypass, audio, SDK, account file, subprocess or network. */
#define main dc_config_probe_unused_core_main
#include "../runtime/dialogue-core/main.c"
#undef main
#include <sys/resource.h>

static void expired(int sig){
    (void)sig;static const char text[]="{\"configured\":false,\"timeout\":true}\n";
    (void)write(STDOUT_FILENO,text,sizeof text-1);_exit(124);
}
int main(int argc,char **argv){
    if(argc!=3||strcmp(argv[1],"--profile")||
       (strcmp(argv[2],"MODEL")&&strcmp(argv[2],"XZ")&&strcmp(argv[2],"DB")))return 64;
    struct rlimit zero={0,0};if(setrlimit(RLIMIT_CORE,&zero))return 1;
    signal(SIGALRM,expired);alarm(2);
    dc_config config;uint64_t start=now_ms();int parsed=configure(&config,argv[2]);uint64_t end=now_ms();
    alarm(0);
    int gain_valid=isfinite(config.gain_db)&&config.gain_db>=-24&&config.gain_db<=24;
    int gain=gain_valid?(int)(config.gain_db*100+(config.gain_db<0?-.5:.5)):0;
    printf("{\"configured\":%s,\"timeout\":false,\"profile\":%u,\"barge_any\":%u,\"idle_ms\":%u,\"tail_ms\":%u,\"gain_centidb\":%d,\"parse_ms\":%llu}\n",
        parsed?"false":"true",!strcmp(argv[2],"MODEL")?1:!strcmp(argv[2],"XZ")?2:3,
        config.barge_any,config.idle_ms,config.tail_ms,gain,(unsigned long long)(end>=start?end-start:0));
    return parsed?2:0;
}
