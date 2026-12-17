/* Original selected source lifetime observation; sole serial owner, off audio.
 * Opaque process-local handle, not wire data, dispatch permission, command/job
 * resource proof, receipt, UNKNOWN resolution or production registration.
 * The issuing original source must be closed before its caller storage dies.
 * Inspect/free require the same consumer address AND original process. */
#ifndef LX06_SELECTED_SOURCE_TOKEN_H
#define LX06_SELECTED_SOURCE_TOKEN_H
#include <stdint.h>
struct selected_source_token;
enum {SELECTED_SOURCE_UNKNOWN=-1,SELECTED_SOURCE_OPEN=1,SELECTED_SOURCE_CLOSED=2};
struct selected_source_state {
 int64_t issuer_pid;
 uint64_t source_incarnation,capture_incarnation,token_incarnation,run,epoch,revision;
 char script_sha256[65],settings_sha256[65],carrier_sha256[65];
 int dispatch_current,retired,original_hold,source_descriptors,ca_descriptor;
};
/* Includes read-only namespace/source validation IO and transient observer FD
 * operations. Off audio; a future factory must borrow a verified snapshot in
 * its legal observation scope, not call this inside a no-IO receipt callback.
 * Strict1 means an authentic handle observation, not dispatch/resource release.
 * Current may latch false while original_hold remains1. Descriptor CLOSED only
 * records successful close of this original owner's own FDs. It does not show
 * all duplicated/transferred OFDs disappeared or a global lease became free.
 * Retained UNKNOWN source/lock/tickets are never released by these APIs. */
int selected_source_token_inspect(struct selected_source_token *,const void *,struct selected_source_state *);
/* Frees only observer metadata. No reference/hold/FD/ticket release. Wrong
 * consumer or fork-inherited same-address handle refuses without mutation. */
int selected_source_token_free(struct selected_source_token *,const void *);
#endif
