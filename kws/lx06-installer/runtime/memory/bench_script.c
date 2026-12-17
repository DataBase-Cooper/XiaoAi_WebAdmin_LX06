/* On-device wall time, including shell startup, DB open, lookup and JSON.
 * Accept only isolated scripts in a private /tmp subdirectory. */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <sys/wait.h>
static double ms(void){
    struct timespec t;
    clock_gettime(CLOCK_MONOTONIC,&t);
    return t.tv_sec*1000.+t.tv_nsec/1e6;
}
static int cmp(const void *x,const void *y){
    double a=*(const double*)x,b=*(const double*)y;
    return (a>b)-(a<b);
}
int main(void){
    double times[100];
    for(int mode=0;mode<3;mode++){
        const char *q=mode==0?"测试地点是哪里":mode==1?"查询记忆城区人民医院复诊地址":"无关的故事内容";
        char cmd[256];
        snprintf(cmd,sizeof cmd,"exec /bin/sh apps/memory_mcp.sh --local grok 0 '%s'",q);
        int ok=0;
        for(int i=0;i<100;i++){
            char line[1024]={0};
            double t=ms();
            FILE *pipe=popen(cmd,"r");
            if(!pipe)return 2;
            char *got=fgets(line,sizeof line,pipe);
            int status=pclose(pipe);
            times[i]=ms()-t;
            if(mode==2)ok+=!got&&WIFEXITED(status)&&WEXITSTATUS(status)==1;
            else ok+=got&&status==0&&!!strstr(line,mode?"可能是南门":"人民公园");
        }
        qsort(times,100,sizeof(double),cmp);
        printf("mode=%d correct=%d/100 ms p50=%.2f p95=%.2f p99=%.2f\n",mode,ok,times[49],times[94],times[98]);
    }
}
