/* A08 private integration candidate. The original action handler/runner remain
 * the executor. No device/production registration or new persistent format. */
#ifndef LX06_RECOGNITION_MODEL_IO_H
#define LX06_RECOGNITION_MODEL_IO_H
#include <stddef.h>
#include <stdint.h>
struct rmio_context;
struct rmio_target { char id[65],script[65]; unsigned capabilities; };
/* Serial synchronous callback: the adapter context and retained views
 * are borrowed until it returns. Same-context reentry into current, readiness,
 * binding, observation or invocation is rejected and invalidates the check.
 * Exact rmio_cancel, rmio_now and diagnostics remain allowed. */
typedef int (*rmio_owner_current)(void *,uint64_t,uint64_t);
struct rmio_context *rmio_create(rmio_owner_current,void *,uint64_t,uint64_t);
/* Refuses to free while an action or owner callback borrows the context.
 * A callback destruction attempt invalidates that check; retry destruction
 * after the outer call returns. No deferred free of caller-held pointers. */
void rmio_destroy(struct rmio_context *);
/* Bind preflight snapshots once, before source acquire/ready, to the caller's
 * original EX writer lock for the same store. No new observation is permitted
 * afterwards. Any partial binding failure invalidates this whole context.
 * Only duplicate descriptors are owned; the original lock is never unlocked. */
int rmio_bind_owner(struct rmio_context *,int store,int owner_lock);
/* Explicit preflight, only with the audio reader closed. The caller supplies
 * its absolute deadline; no readiness callback starts scripts or extends it. */
int rmio_observe(struct rmio_context *,const struct rmio_target *,uint64_t);
int rmio_available(struct rmio_context *,const struct rmio_target *);
/* Explicit FINAL status check after reader close, under the SAME bound owner
 * lock and snapshot. A failed check clears readiness. Never extends a budget. */
int rmio_refresh(struct rmio_context *,const struct rmio_target *,const char *,unsigned,uint64_t);
int rmio_current(struct rmio_context *,uint64_t,uint64_t);
uint64_t rmio_now(struct rmio_context *);
/* Borrowed serial owner state; it persists across one-FINAL model chains. */
struct lx06_system_clock;
struct lx06_system_clock *rmio_reference_clock(struct rmio_context *);
int rmio_invoke(struct rmio_context *,const struct rmio_target *,const char *,
                const char *,unsigned,uint64_t,char [8193],size_t *);
void rmio_cancel(struct rmio_context *,const char *);
/* Diagnostics describe lifecycle evidence, never capability or completion. */
struct rmio_diagnostics {unsigned starts,stops,reaped,unknown,successors;};
void rmio_diagnostics(struct rmio_context *,struct rmio_diagnostics *);
#endif
