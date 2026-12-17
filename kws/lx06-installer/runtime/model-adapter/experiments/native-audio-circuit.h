/* Independent supervisor policy experiment. No SDK, snapshot or account bytes.
 * The caller must validate the actual mico PID/birthtick and software hashes.
 * This module never discovers, starts, kills or restarts an official process.
 */
#ifndef LX06_NATIVE_AUDIO_CIRCUIT_H
#define LX06_NATIVE_AUDIO_CIRCUIT_H
#include <stdint.h>

enum nac_reason {
 NAC_NONE=0,NAC_SUPERVISOR_RESTART=1,NAC_CAPTURE_FAILED=2,NAC_BROKER_EXIT=3,
 NAC_CONFIG_CHANGED=4,NAC_FACTORY_CHANGED=5,NAC_METADATA_LOST=6,
 NAC_STORAGE_FAILED=7,NAC_IDENTITY_CHANGED=8,NAC_EPOCH_CHANGED=9
};
enum nac_phase { NAC_NEW_REQUEST=0,NAC_DISPATCHED=1,NAC_PCM_STARTED=2,NAC_UNCERTAIN=3,NAC_CANCELLED=4 };
enum nac_route { NAC_NATIVE=1,NAC_LEGACY=2,NAC_DROP_OLD=3 };
struct nac_epoch { uint32_t pid;uint64_t birth_ticks;unsigned char exe_sha256[32],sdk_sha256[32]; };
typedef void (*nac_stop_output)(void *context,unsigned reason);
struct nac_circuit {
 int directory_fd,lock_fd,opened;
 struct nac_epoch epoch;
 unsigned attempted,disabled,ready,reason,stop_called;
 nac_stop_output stop_output;void *context;
};
/* Root-owned directory 0700; marker/lock regular 0600, one hardlink each.
 * A single supervisor owns the flock. Bad storage fails closed, never repairs
 * a corrupt marker by silently permitting a fresh same-epoch attempt. */
int nac_open(struct nac_circuit *,const char *directory,const struct nac_epoch *,nac_stop_output,void *);
void nac_close(struct nac_circuit *);
/* Persist attempted BEFORE returning1, so even a crash during launch consumes
 * this epoch's only attempt. No same-epoch broker restart or cache replay. */
int nac_claim_attempt(struct nac_circuit *);
int nac_mark_ready(struct nac_circuit *);
/* Disable in memory and stop self-owned output BEFORE potentially slow I/O.
 * The injected stop callback must only revoke this supervisor's own outputs. */
int nac_trip(struct nac_circuit *,unsigned reason);
/* Only a real new PID/birthtick resets the breaker. A hash change alone does
 * not create an artificial new epoch or permit another native attempt. */
int nac_observe_epoch(struct nac_circuit *,const struct nac_epoch *);
/* Selection after failure/initial readiness, never an instruction to replay an
 * existing request. Dispatched, PCM, uncertain and cancelled old work is dropped. */
enum nac_route nac_choose(const struct nac_circuit *,enum nac_phase);
#endif
