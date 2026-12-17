/* Original scalar CTL completion proof, shared by retained runtime and
 * generated-artifact native owners. The caller owns source identity/current
 * checks; this function reads only the original parsed extension schema and
 * the row already produced by the original CTL parser. */
#ifndef LX06_CTL_COMPLETION_PROOF_INC
#define LX06_CTL_COMPLETION_PROOF_INC
#ifndef LX06_PARAMETER_COMPLETION_FIXTURE
#error "CTL completion proof is fixture-only"
#endif
#include "parameter-preparation.h"
static int ctl_completion_schema_approve(const struct ext_schema *schema,const char *app,const struct cfg_row *row) {
    if(!schema||!app||!*app||!row)return -1;
    const xz_json_doc *d=&schema->doc;
    int bindings=xz_json_object_get(d,0,"default_bindings"),missing=0;
    for(size_t a=0;a<row->arg_count;a++)if(row->args[a].ref[0]) {
        size_t r;for(r=0;r<row->ref_count;r++)if(!strcmp(row->args[a].ref,row->refs[r]))break;
        if(r<row->ref_count)continue;
        int found=0;
        for(int b=bindings<0?-1:d->tokens[bindings].first_child;b>=0;b=d->tokens[b].next_sibling) {
            char source[80];if(!ext_text(d,b,"source",source,sizeof(source),1))return -1;
            int map=xz_json_object_get(d,b,"map");
            for(int q=map<0?-1:d->tokens[map].first_child;q>=0;q=d->tokens[q].next_sibling) {
                int target=xz_json_object_get(d,q,"target");char kind[16],name[81];
                if(!ext_text(d,target,"kind",kind,sizeof(kind),1)||!ext_text(d,target,"name",name,sizeof(name),1))return -1;
                int matches=!strcmp(kind,"slot")&&!strcmp(name,row->args[a].ref);
                if(!strcmp(kind,"op_param")) {
                    char target_app[81],op[81];
                    if(!ext_text(d,target,"app",target_app,sizeof(target_app),1)||
                       !ext_text(d,target,"op",op,sizeof(op),1))return -1;
                    matches=!strcmp(target_app,app)&&!strcmp(op,row->op)&&!strcmp(name,row->args[a].key);
                }
                if(!matches)continue;
                if(xz_json_object_get(d,target,"item_field")>=0)return -1;
                if(strncmp(source,"settings.",9))return -1; /* bounded scalar first slice */
                int f=ext_field_index(schema,source+9);
                if(f<0)return -1;
                const char *type=schema->fields[f].type;
                if(strcmp(type,"text")&&strcmp(type,"number")&&strcmp(type,"checkbox")&&strcmp(type,"select"))return -1;
                found++;
            }
        }
        if(found!=1||++missing>PP_FIELDS)return -1;
    }
    return missing?0:-1;
}
#endif
