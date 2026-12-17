/* Synthetic C/C++ codec fixture, no sockets or real process metadata. */
#include "native-broker-supervision-wire.h"
#include <stdio.h>
static unsigned assertions;
#define CHECK(x) do{assertions++;if(!(x)){fprintf(stderr,"codec assertion %u\n",assertions);return 1;}}while(0)
int main(void){
 struct nbs_supervision_state s={NBS_READY,3,5,UINT64_C(0x1122334455667788),9,11,13,7,15},out;
 unsigned char wire[65],old[65],bad[65];memset(wire,0xcc,sizeof(wire));
 for(unsigned kind=1;kind<=3;kind++){
  s.kind=kind;CHECK(!nbs_encode(wire,64,&s));CHECK(wire[64]==0xcc);CHECK(!memcmp(wire,"NBS1",4));
  CHECK(wire[16]==0x88&&wire[23]==0x11&&nbs_u32(wire+52)==0);CHECK(!nbs_decode(wire,64,&out));
  CHECK(out.kind==s.kind&&out.mico_pid==s.mico_pid&&out.broker_pid==s.broker_pid&&out.mico_birth==s.mico_birth&&
        out.factory_generation==s.factory_generation&&out.broker_birth==s.broker_birth&&
        out.capability_generation==s.capability_generation&&out.worker_pid==s.worker_pid&&out.worker_birth==s.worker_birth);
 }
 memcpy(old,wire,sizeof(wire));
 for(size_t n=0;n<65;n++)if(n!=64){CHECK(nbs_encode(wire,n,&s));CHECK(!memcmp(wire,old,sizeof(wire)));CHECK(nbs_decode(wire,n,&out));}
 CHECK(nbs_encode(wire,65,&s)&&nbs_decode(wire,65,&out));CHECK(nbs_encode(NULL,64,&s)&&nbs_encode(wire,64,NULL));
 CHECK(nbs_decode(NULL,64,&out)&&nbs_decode(wire,64,NULL));
 for(unsigned index=0;index<4;index++){memcpy(bad,old,sizeof(bad));bad[index]^=0x80;CHECK(nbs_decode(bad,64,&out));}
 const unsigned pid_offsets[3]={8,12,48};
 for(unsigned i=0;i<3;i++)for(unsigned j=0;j<3;j++){
  memcpy(bad,old,sizeof(bad));nbs_put32(bad+pid_offsets[i],j==2?UINT32_MAX:j);CHECK(nbs_decode(bad,64,&out));
 }
 const unsigned wide_offsets[5]={16,24,32,40,56};
 for(unsigned i=0;i<5;i++){memcpy(bad,old,sizeof(bad));nbs_put64(bad+wide_offsets[i],0);CHECK(nbs_decode(bad,64,&out));}
 for(unsigned value=0;value<8;value++)if(value<1||value>3){memcpy(bad,old,sizeof(bad));nbs_put32(bad+4,value);CHECK(nbs_decode(bad,64,&out));}
 for(unsigned index=52;index<56;index++){memcpy(bad,old,sizeof(bad));bad[index]=1;CHECK(nbs_decode(bad,64,&out));}
 s.kind=4;CHECK(nbs_encode(wire,64,&s));s.kind=1;s.worker_pid=1;CHECK(nbs_encode(wire,64,&s));
 printf("{\"passed\":true,\"assertions\":%u,\"bytes\":64,\"synthetic_only\":true}\n",assertions);return 0;
}
