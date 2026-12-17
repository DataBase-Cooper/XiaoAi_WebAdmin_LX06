/* One original matcher TU, with existing analysis introspection. Host only. */
#if !defined(LX06_REV11_ANALYSIS_FIXTURE) || !defined(LX06_REV11_TEMPLATE_FIXTURE) || !defined(LX06_PREFLIGHT_DRAFT_FIXTURE)
#error "native full projection analysis is fixture-only"
#endif
#include "declaration-reader.c"
#define LX06_PREFLIGHT_MATCHER_INCLUDED
#include "matcher-preflight.c"
_Static_assert(CFG_CANDIDATES==1024,"review analysis/matcher capacity together");
size_t da_capacity(void) { return CFG_CANDIDATES; }
const char *da_app(const struct decl_table *t) { return t?t->app:NULL; }
size_t da_count(const struct decl_table *t,int scope) {
    return !t||scope<0||scope>=DECL_SCOPES?SIZE_MAX:t->count[scope];
}
/* Prove this table belongs to the SAME effective cfg in a review callback. */
int da_owned(const struct decl_table *t,const struct cfg *effective) {
    return t&&effective&&t->source==effective;
}
const char *da_control(const struct decl_table *t,int field) {
    struct cfg_control c;
    if(t&&t->source&&!t->source->app_count&&!t->app[0]&&field>=0&&field<3) return "";
    if(!t||!t->source||cfg_control_view(t->source,t->app,&c)) return NULL;
    switch(field) {
    case 0:return c.exit?c.exit:"";
    case 1:return c.hangup?c.hangup:"";
    case 2:return c.bargein?c.bargein:"";
    default:return NULL;
    }
}
