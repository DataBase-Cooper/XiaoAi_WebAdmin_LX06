#define _GNU_SOURCE
#include "generator-declaration.h"
#include <stdlib.h>
#include <string.h>

int gen_verify_fd(int fd, const char *app,
                  const struct gen_field *fields, size_t field_count,
                  const struct gen_candidate *candidates, size_t candidate_count,
                  struct gen_summary *out) {
    if(!out || !app || !fields || !field_count || field_count>CFG_ENTRIES ||
       (candidate_count && !candidates) || candidate_count>DECL_SCOPES*CFG_CANDIDATES)
        return CFG_INVALID;
    struct cfg *c=malloc(sizeof(*c));
    struct decl_table *t=malloc(sizeof(*t));
    if(!c || !t) { free(c); free(t); return CFG_CAPACITY; }
    int rc=decl_read_fd(fd,c);
    if(rc) goto done;
    rc=CFG_INVALID;
    if(c->app_count!=1 || strcmp(c->apps[0],app) || c->count!=field_count) goto done;
    for(size_t i=0;i<field_count;i++) {
        if(!fields[i].key || !fields[i].value ||
           strcmp(c->entries[i].key,fields[i].key) ||
           strcmp(c->arena+c->entries[i].offset,fields[i].value)) goto done;
    }
    struct cfg_metadata meta;
    struct cfg_bridge_app view;
    if(cfg_metadata_view(c,&meta) ||
       cfg_bridge_app_view(c,app,CFG_SESSION_COMMAND,&view)) goto done;
    /* This emitter is an inert phone-bridge declaration, with unresolved
     * placeholders. Incompleteness must not be represented as readiness. */
    if(meta.mode!=CFG_MODE_PHONE_BRIDGE || !meta.bridge_enabled || !meta.protocol_declared ||
       meta.host_state!=CFG_FIELD_PLACEHOLDER || meta.port_state!=CFG_FIELD_PLACEHOLDER ||
       meta.token_state!=CFG_FIELD_PLACEHOLDER) goto done;
    rc=decl_compile(c,app,t);
    if(rc) goto done;
    rc=CFG_INVALID;
    size_t seen[DECL_SCOPES]={0};
    int previous=0;
    for(size_t i=0;i<candidate_count;i++) {
        const struct gen_candidate *expected=&candidates[i];
        int s=expected->scope;
        if(s<previous || s<0 || s>=DECL_SCOPES || !expected->phrase) goto done;
        previous=s;
        struct lx06_match_candidate actual;
        if(decl_candidate(t,(enum decl_scope)s,seen[s]++,"fixture.sh",&actual) ||
           actual.line!=expected->line || strcmp(actual.phrase,expected->phrase)) goto done;
        if(s==DECL_CTL) {
            const char *row=decl_ctl_row(t,seen[s]-1);
            if(!row || !expected->ctl_row || strcmp(row,expected->ctl_row)) goto done;
        } else if(expected->ctl_row) goto done;
    }
    struct gen_summary next={0};
    for(int s=0;s<DECL_SCOPES;s++) {
        if(seen[s]!=t->count[s]) goto done;
        next.counts[s]=seen[s];
    }
    next.entries=c->count; next.phrase_bytes=t->used;
    next.channel_start_ms=meta.start_ms; next.channel_max_ms=meta.max_ms;
    next.control_start_ms=view.control.start_ms; next.control_max_ms=view.control.max_ms;
    next.control_enabled=view.control.enabled;
    next.local_window=meta.local_window; next.official_channel=meta.official_channel;
    *out=next; rc=CFG_OK;
done:
    free(t); free(c); return rc;
}
