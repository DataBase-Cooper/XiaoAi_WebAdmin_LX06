/* Independent Unicode normalization conformance vectors and UTF-8 boundaries. */
#include "../../../../runtime/common/unicode-nfc.h"
#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static size_t encode(char *out,uint32_t c){
    if(c<128){out[0]=(char)c;return 1;}
    if(c<2048){out[0]=(char)(0xc0|(c>>6));out[1]=(char)(0x80|(c&63));return 2;}
    if(c<65536){out[0]=(char)(0xe0|(c>>12));out[1]=(char)(0x80|((c>>6)&63));out[2]=(char)(0x80|(c&63));return 3;}
    out[0]=(char)(0xf0|(c>>18));out[1]=(char)(0x80|((c>>12)&63));out[2]=(char)(0x80|((c>>6)&63));out[3]=(char)(0x80|(c&63));return 4;
}
static void check(const char *s,int expected){assert(lx06_unicode_nfc_name(NULL,s)==expected);}
int main(int argc,char **argv){
    assert(argc==2);FILE *file=fopen(argv[1],"rb");assert(file);
    char line[4096];unsigned rows=0,checks=0,line_number=0;
    while(fgets(line,sizeof line,file)){
        line_number++;if(line[0]=='#'||line[0]=='@'||line[0]=='\n'||line[0]=='\r')continue;
        char values[5][1024]={{0}};size_t counts[5]={0},lengths[5]={0};char *cursor=line;
        for(unsigned column=0;column<5;column++){
            while(*cursor!=';'){
                while(*cursor==' '||*cursor=='\t')cursor++;
                if(*cursor==';')break;
                char *end;unsigned long cp=strtoul(cursor,&end,16);assert(end!=cursor&&cp<=0x10ffff);
                assert(lengths[column]+5<sizeof values[column]);
                lengths[column]+=encode(values[column]+lengths[column],(uint32_t)cp);counts[column]++;cursor=end;
            }cursor++;
        }
        for(unsigned i=0;i<5;i++){
            int expected=counts[i]>0&&counts[i]<=32&&!strcmp(values[i],values[i<3?1:3]);
            int actual=lx06_unicode_nfc_name(NULL,values[i]);
            if(actual!=expected){fprintf(stderr,"NormalizationTest line %u column %u expected %d actual %d\n",line_number,i+1,expected,actual);return 1;}
            checks++;
        }rows++;
    }
    assert(!ferror(file)&&!fclose(file)&&rows>19000);
    check(NULL,0);check("",0);check("ASCII",1);check("\xc3\xa9",1);check("e\xcc\x81",0);
    check("\xe1\xb8\x8a\xcc\xa3",0);check("\xe1\xb8\x8c\xcc\x87",1);
    check("\xcd\x84",0);check("\xe0\xa5\x98",0);check("\xe2\x84\xab",0);
    check("\xef\xac\x81",1);check("\xea\xb0\x80",1);check("\xea\xb0\x81",1);
    check("\xe1\x84\x80\xe1\x85\xa1",0);check("\xea\xb0\x80\xe1\x86\xa8",0);
    check("\xcc\x81",1);check("\xcc\x81\xcc\xa3",0);check("A\xcc\x85\xcc\x81",1);
    check("\xc0\x80",0);check("\xc1\x81",0);check("\xed\xa0\x80",0);check("\xf4\x90\x80\x80",0);
    check("\xf8\x88\x80\x80\x80",0);check("\x80",0);check("\xe2\x82",0);check("\xf0\x90\x80",0);
    char ascii[34];memset(ascii,'a',32);ascii[32]=0;check(ascii,1);ascii[32]='a';ascii[33]=0;check(ascii,0);
    char supplementary[133]={0};for(unsigned i=0;i<32;i++)memcpy(supplementary+i*4,"\xf0\x90\x80\x80",4);
    check(supplementary,1);memcpy(supplementary+128,"\xf0\x90\x80\x80",4);check(supplementary,0);
    /* Name grammar belongs to original EO: provider does not narrow scalar
     * NFC acceptance into compatibility normalization or ASCII-only names. */
    check(":",1);check("\xc2\x80",1);check("\xef\xb7\x90",1);
    printf("{\"unicode\":\"%s\",\"official_rows\":%u,\"official_columns\":%u,\"utf8_and_name_boundaries\":true}\n",LX06_NFC_UNICODE_VERSION,rows,checks);
    return 0;
}
