/* Host process only: lifetime, boundary and mutation checks under ASan/UBSan. */
#include "ctl-config.h"
#include <assert.h>
#include <stdlib.h>
#include <string.h>

int main(void) {
    const char *header="# LX06-PHONE-APP: qishui\n# LX06-QISHUI-AUDIO: mic=close,speaker=open,ring=close\n"
                       "# LX06-EXIT-QISHUI: 退出\n# LX06-QISHUI-CONNECT-TIMEOUT: 30000\n";
    struct cfg *c=malloc(sizeof(*c)); assert(c);
    assert(!cfg_parse(header,strlen(header),c));
    struct cfg_bridge_app v;
    char transient[]="qishui";
    assert(!cfg_bridge_app_view(c,transient,CFG_SESSION_COMMAND,&v));
    assert(v.app==c->apps[0]); memset(transient,'x',sizeof(transient)-1);
    assert(!strcmp(v.app,"qishui"));
    assert(v.audio_present==7&&v.audio_open==CFG_AUDIO_SPEAKER&&v.connect_timeout_ms==30000);
    struct cfg_bridge_app before; memset(&v,0x5a,sizeof(v)); memcpy(&before,&v,sizeof(v));
    assert(cfg_bridge_app_view(c,"absent",CFG_SESSION_COMMAND,&v)==CFG_INVALID);
    assert(!memcmp(&before,&v,sizeof(v)));
    /* Fuzz declarations, not a second caps checker. The same cfg parser first
     * validates bounded headers; read views only when that parser succeeds. */
    const char *prefix="# LX06-PHONE-APPS: demo\n# LX06-DEMO-AUDIO: ";
    char text[512]; unsigned seed=211113;
    for(size_t round=0;round<4000;round++) {
        size_t n=round%256, offset=strlen(prefix);
        memcpy(text,prefix,offset);
        for(size_t i=0;i<n;i++) { seed=seed*1664525U+1013904223U; text[offset+i]=(char)(seed>>24); }
        text[offset+n]='\n';
        if(!cfg_parse(text,offset+n+1,c)) (void)cfg_bridge_app_view(c,"demo",CFG_SESSION_SILENT,&v);
    }
    for(size_t i=0;i<=strlen(header);i++) {
        char *exact=malloc(i?i:1); assert(exact); memcpy(exact,header,i);
        if(!cfg_parse(exact,i,c)) (void)cfg_bridge_app_view(c,"qishui",CFG_SESSION_SILENT,&v);
        free(exact);
    }
    assert(cfg_bridge_app_view(NULL,"demo",CFG_SESSION_SILENT,&v)==CFG_INVALID);
    assert(cfg_bridge_app_view(c,NULL,CFG_SESSION_SILENT,&v)==CFG_INVALID);
    assert(cfg_bridge_app_view(c,"demo",CFG_SESSION_SILENT,NULL)==CFG_INVALID);
    free(c); return 0;
}
