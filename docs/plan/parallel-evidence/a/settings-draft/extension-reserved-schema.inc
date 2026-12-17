/* HOST ONLY / PROVISIONAL(P-20261113-2110-A/2205-A).
 * Included inside the ORIGINAL ext_parse translation unit by the preparer.
 * Exact owner keys only; no prefix reservation, parser or disk migration. */
#ifndef LX06_EXTENSION_RESERVED_SCHEMA_FIXTURE
#error "reserved schema review is fixture-only"
#endif
static int ext_settings_reserved(const char *name) {
    return !strcmp(name,"lx06_ctl_v1")||!strcmp(name,"lx06_extension_intent_v1");
}
