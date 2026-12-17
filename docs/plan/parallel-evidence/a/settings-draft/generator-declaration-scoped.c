#define _GNU_SOURCE
#include "generator-declaration-scoped.h"

/* Compile the complete ORIGINAL verifier with only its two reader/compiler
 * seams projected to their original scoped forms. No copied verifier body,
 * altered pin, second parser, global callback or thread-local authority. The
 * original header is already included, so its public ABI is never projected. */
static int gen_verify_scoped_impl(int fd,const char *app,
                  const struct gen_field *fields,size_t field_count,
                  const struct gen_candidate *candidates,size_t candidate_count,
                  struct gen_summary *out,cfg_list_approve approve,void *context,cfg_startup_approve startup);
static int gen_scoped_read(int fd,struct cfg *c,cfg_list_approve approve,void *ctx,cfg_startup_approve startup) {
#ifdef LX06_STARTUP_LIST_FIXTURE
    if(startup)return decl_read_fd_startup(fd,c,approve,ctx,startup);
#else
    if(startup)return CFG_INVALID;
#endif
    return decl_read_fd_rows(fd,c,approve,ctx);
}
static int gen_scoped_compile(const struct cfg *c,const char *app,struct decl_table *t,
        cfg_list_approve approve,void *ctx,cfg_startup_approve startup) {
#ifdef LX06_STARTUP_LIST_FIXTURE
    if(startup)return decl_compile_startup(c,app,t,approve,ctx,startup);
#else
    if(startup)return CFG_INVALID;
#endif
    return decl_compile_rows(c,app,t,approve,ctx);
}
#define gen_verify_fd(...) gen_verify_scoped_impl(__VA_ARGS__,cfg_list_approve approve,void *context,cfg_startup_approve startup)
#define decl_read_fd(fd,c) gen_scoped_read((fd),(c),approve,context,startup)
#define decl_compile(c,app,t) gen_scoped_compile((c),(app),(t),approve,context,startup)
#include "generator-declaration.c"
#undef decl_compile
#undef decl_read_fd
#undef gen_verify_fd

int gen_verify_fd_rows(int fd,const char *app,
                  const struct gen_field *fields,size_t field_count,
                  const struct gen_candidate *candidates,size_t candidate_count,
                  struct gen_summary *out,cfg_list_approve approve,void *context) {
    if(!approve)return CFG_INVALID;
    return gen_verify_scoped_impl(fd,app,fields,field_count,candidates,candidate_count,out,approve,context,NULL);
}

int gen_verify_fd_startup(int fd,const char *app,
                  const struct gen_field *fields,size_t field_count,
                  const struct gen_candidate *candidates,size_t candidate_count,
                  struct gen_summary *out,cfg_list_approve approve,void *context,cfg_startup_approve startup) {
    if(!approve||!startup)return CFG_INVALID;
    return gen_verify_scoped_impl(fd,app,fields,field_count,candidates,candidate_count,out,approve,context,startup);
}
