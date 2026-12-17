/* Private host fixture, not device acceptance or a dialer. */
#include "ctl-config.h"
#include <assert.h>
#include <stdlib.h>
#include <string.h>

int main(void) {
    struct cfg *c=malloc(sizeof(*c)); assert(c);
    struct cfg_metadata v,before;
    const char *header="# LX06-BRIDGE: on\n# LX06-PHONE-APPS: doubao,qishui\n"
                       "# LX06-PHONE-HOST: @@HOST@@\n# LX06-PHONE-PORT: @@PORT@@\n# LX06-PHONE-TOKEN: @@TOKEN@@\n";
    assert(!cfg_parse(header,strlen(header),c));
    assert(!cfg_metadata_view(c,&v));
    assert(v.bridge_enabled&&v.app_count==2&&v.port_state==CFG_FIELD_PLACEHOLDER&&v.port==0);
    /* This value-only public view retains no borrowed/secret pointers. */
    memset(c,0,sizeof(*c)); assert(v.app_count==2&&v.port_state==CFG_FIELD_PLACEHOLDER);
    const char *bad="# LX06-BRIDGE: on\n# LX06-PHONE-APPS: demo\n# LX06-PHONE-PORT: 65536\n";
    assert(!cfg_parse(bad,strlen(bad),c));
    memset(&v,0x5a,sizeof(v)); memcpy(&before,&v,sizeof(v));
    assert(cfg_metadata_view(c,&v)==CFG_INVALID); assert(!memcmp(&before,&v,sizeof(v)));
    for(size_t i=0;i<=strlen(header);i++) {
        char *exact=malloc(i?i:1); assert(exact); memcpy(exact,header,i);
        if(!cfg_parse(exact,i,c)) (void)cfg_metadata_view(c,&v);
        free(exact);
    }
    unsigned seed=211138;
    const char *prefixes[]={"# LX06-AUDIO-MODE: ","# LX06-PHONE-PORT: ","# LX06-PHONE-APPS: ","# LX06-BRIDGE: "};
    char text[512];
    for(size_t round=0;round<4000;round++) {
        const char *prefix=prefixes[round%4]; size_t offset=strlen(prefix),n=round%256;
        memcpy(text,prefix,offset);
        for(size_t i=0;i<n;i++) { seed=seed*1664525U+1013904223U; text[offset+i]=(char)(seed>>24); }
        text[offset+n]='\n';
        if(!cfg_parse(text,offset+n+1,c)) (void)cfg_metadata_view(c,&v);
    }
    free(c); return 0;
}
