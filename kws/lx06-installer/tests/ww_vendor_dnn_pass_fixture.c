#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <stdlib.h>
extern void *AFE_DnnInit(void);
extern int xaudio_wrapper_dnn(void*,const void*,int,void*,int*);
int main(void) {
 void *afe=AFE_DnnInit(); if (!afe || afe==(void*)-1) return 2;
 void *wrapper=afe; int16_t in[320],out[320]; int emitted=0;
 for(int f=0;f<8;f++) {
  for(int j=0;j<160;j++){in[j]=(int16_t)(1+f*160+j);in[160+j]=(int16_t)(-1-f*160-j);}
  memset(out,0x55,sizeof out); int n=-9;
  int rc=xaudio_wrapper_dnn(&wrapper,in,sizeof in,out,&n);
  printf("call=%d rc=%d bytes=%d",f,rc,n);
  if(rc==0){if(n!=640)return 3; for(int j=0;j<160;j++)if(out[j]!=(int16_t)(1+emitted*160+j)||out[160+j]!=(int16_t)(-1-emitted*160-j)){printf(" mismatch_at=%d got=%d,%d\n",j,out[j],out[160+j]);return 4;} printf(" first=%d ref=%d",out[0],out[160]); emitted++;}
  else if(rc!=-1)return 5;
  puts("");
 }
 if(emitted<1)return 6;
 printf("PASS actual vendor wrapper and queues; matching output frames=%d\n",emitted);
 return 0;
}
