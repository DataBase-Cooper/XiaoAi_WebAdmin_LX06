/* Transport/descriptor boundary only: original mode parser and session lease.
 * No normal profile/source/audio acceptance is claimed by this small probe. */
#define _GNU_SOURCE
#include "../../../../hooks/xiaoai/session-owner.h"
#include "../../../../runtime/dialogue-core/mode_gate.h"
#include <stdlib.h>
int main(int argc,char **argv) {
    if(argc!=3||strcmp(argv[1],"--phone-fd"))return 2;
    int fd=atoi(argv[2]);dc_mode_request request;char nine[3];
    struct lx06_session_record record;char name[LX06_SESSION_NAME_SIZE];
    if(fd<10||dc_mode_read_request(fd,DC_MODE_PHONE,&request)||close(fd)||
       !lx06_session_identity(&record,name)||record.group!=(uint32_t)getpgrp()||
       strcmp(name,"fixture.sh")||strcmp(request.script,"fixture.sh")||
       strcmp(request.source,"local_wake")||strcmp(request.wake,getenv("LX06_SENDER_EXPECT_WAKE"))||
       read(9,nine,sizeof nine)!=3||memcmp(nine,"fd9",3))return 3;
    FILE *f=fopen(getenv("LX06_SENDER_STARTED"),"w");if(!f)return 4;
    fprintf(f,"original-request fd=%d fd9=retained lease=owned\n",fd);if(fclose(f))return 4;
    for(int i=0;i<2000;i++){if(!access(getenv("LX06_SENDER_RELEASE"),F_OK))return 0;usleep(1000);}
    return 5;
}
