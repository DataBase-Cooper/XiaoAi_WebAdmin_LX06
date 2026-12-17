/* Internal selected-script composition. No IPC fields or saved format.
 * T10/T14 still gate production registration. The source owner, never the
 * transport caller, creates this opaque loan from its retained files/lock. */
#ifndef LX06_SELECTED_SCRIPT_PROFILE_H
#define LX06_SELECTED_SCRIPT_PROFILE_H
#include "ctl-config.h"
#include "selected-source-token.h"
struct eo_saved_source;
struct selected_script_profile;
struct selected_script_connection {
    const char *host,*ca_file,*token;
    unsigned port;
    unsigned char spki[32];
};
/* Original source-owner deterministic channel entry. Compile declarations from
 * the retained effective object and retain the original WT1 dispatch result.
 * Receiver metadata cannot call this implicitly. Identity belongs to the
 * original event owner; a repeated/older event cannot create another selection.
 * Unfenced KWS/legacy-direct and model entries are not supplied by this API. */
int selected_script_match(struct eo_saved_source *,const char *source,
    const char *text,const char *app,uint64_t owner,uint64_t epoch);
void selected_script_discard(struct eo_saved_source *);
struct selected_script_profile *selected_script_capture(struct eo_saved_source *,
    const char *script,const char *source,const char *wake,const char *app,
    uint64_t owner,uint64_t epoch);
/* Strict 1 only while the original selection, files, lock and CA are current.
 * Failure latches; restoring old bytes cannot revive an invalidated loan. */
int selected_script_current(void *);
int selected_script_connection(struct selected_script_profile *,struct selected_script_connection *);
int selected_script_controls(struct selected_script_profile *,struct cfg_bridge_app *);
void selected_script_invalidate(struct eo_saved_source *);
/* Sole serial consumer calls after closing transport AND reaping any original
 * session ticket. No fabricated resource proof is accepted by this API. */
void selected_script_release(struct selected_script_profile *);
/* Internal issuer: only original profile owner after actual capture. Observer
 * metadata alone, bound to the exact original transport owner and consumer. */
struct selected_source_token *selected_script_token_open(struct selected_script_profile *,const void *,uint64_t,uint64_t,const void *);
void selected_script_tokens_retire(struct selected_script_profile *,const void *,uint64_t,uint64_t);
#ifdef LX06_SELECTED_FLOW_PROFILE_FIXTURE
struct eo_owner;struct eo_origin;struct eo_view;
/* Sole serial transfer of the existing source hold, never a second hold.
 * Exact retained selection/session/FLOW identity and one consumer address.
 * Failed/cancelled/UNKNOWN keeps this transfer until original closed proof. */
int selected_script_flow_handoff(struct selected_script_profile *,struct eo_owner *,
    const struct eo_origin *,uint64_t session_run,uint64_t epoch,uint64_t flow_run,const void *consumer);
int selected_script_flow_held(struct selected_script_profile *,struct eo_owner *,
    const struct eo_origin *,uint64_t session_run,uint64_t epoch,uint64_t flow_run,const void *consumer);
int selected_script_flow_release(struct selected_script_profile *,const void *,const struct eo_origin *,
    int (*proof)(void *,const struct eo_view *,const struct eo_origin *),void *);
#endif
#endif
