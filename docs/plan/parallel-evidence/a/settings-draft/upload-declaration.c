#define _GNU_SOURCE
#include "upload-declaration.h"
#include <stdlib.h>
#include <string.h>
#include "upload-normalize.inc"

int upload_decl_parse(const unsigned char *data, size_t length, const char *app,
                      struct upload_declaration *out) {
    if(!data || !length || !app || !out) return CFG_INVALID;
    size_t normalized=0;
    unsigned char *raw=app_upload_crstrip(data,length,&normalized);
    if(!raw) return CFG_CAPACITY;
    /* Original normalizer returns the borrowed input for ELF. This consumer
     * does not reinterpret that binary or change legacy ELF upload policy. */
    if(raw==data) return CFG_INVALID;
    struct upload_declaration *next=calloc(1,sizeof(*next));
    int rc=CFG_CAPACITY;
    if(!next) goto done;
    rc=cfg_parse_script((const char *)raw,normalized,&next->config,&next->header_bytes);
    if(rc) goto done;
    struct cfg_metadata metadata;
    struct cfg_bridge_app view;
    rc=cfg_metadata_view(&next->config,&metadata);
    if(rc) goto done;
    /* Session kind is fixture input fixed to command, never inferred from
     * an App name/audio bit. Production must obtain it from its caps owner. */
    rc=cfg_bridge_app_view(&next->config,app,CFG_SESSION_COMMAND,&view);
    if(rc) goto done;
    rc=decl_compile(&next->config,app,&next->table);
    if(rc) goto done;
    next->normalized_bytes=normalized;
    *out=*next;
    out->table.source=&out->config;
done:
    if(next) {
        volatile unsigned char *p=(unsigned char *)next;
        for(size_t i=0;i<sizeof(*next);i++) p[i]=0;
    }
    free(next);
    /* Same normalized bytes can contain credentials. Retain no private copy. */
    { volatile unsigned char *p=raw; for(size_t i=0;i<normalized;i++) p[i]=0; }
    free(raw);
    return rc;
}
