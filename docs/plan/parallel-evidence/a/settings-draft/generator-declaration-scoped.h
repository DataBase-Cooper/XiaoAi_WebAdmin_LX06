/* Same-artifact completion owner for the unchanged native generator verifier.
 * Private host ABI; no product registration or runtime capability. */
#ifndef LX06_GENERATOR_DECLARATION_SCOPED_H
#define LX06_GENERATOR_DECLARATION_SCOPED_H
#ifndef LX06_PARAMETER_COMPLETION_FIXTURE
#error "scoped generator declaration is fixture-only"
#endif
#include "generator-declaration.h"

/* The native owner supplies original proof from this artifact's parsed
 * extension. The original gen_verify_fd remains strict and unchanged. */
int gen_verify_fd_rows(int fd,const char *app,
                  const struct gen_field *fields,size_t field_count,
                  const struct gen_candidate *candidates,size_t candidate_count,
                  struct gen_summary *out,cfg_list_approve approve,void *context);
int gen_verify_fd_startup(int,const char *,const struct gen_field *,size_t,
    const struct gen_candidate *,size_t,struct gen_summary *,cfg_list_approve,void *,cfg_startup_approve);
#endif
