/* Private host-only complete upload -> unique native declaration object. */
#ifndef LX06_UPLOAD_DECLARATION_DRAFT_H
#define LX06_UPLOAD_DECLARATION_DRAFT_H
#ifndef LX06_REV11_UPLOAD_FIXTURE
#error "revision11 upload declaration is fixture-only"
#endif
#ifndef LX06_REV11_TEMPLATE_FIXTURE
#error "revision11 complete matcher budget is fixture-only"
#endif
#include "declaration-reader.h"
struct upload_declaration {
    struct cfg config;
    struct decl_table table; /* borrows THIS config, never a freed temporary */
    size_t normalized_bytes, header_bytes;
};
/* Complete immutable upload bytes, before the original CR stripping step.
 * Never execute the body. Text normalizes through the exact original webd
 * function; ELF remains outside this declaration consumer. One original cfg
 * parser and one complete projection. Atomic output; input may not overlap
 * out. Host must bound total upload size before calling. No upload admission,
 * auth/lease, store write, runtime permission, or product interface. */
int upload_decl_parse(const unsigned char *data, size_t length, const char *app,
                      struct upload_declaration *out);
#endif
