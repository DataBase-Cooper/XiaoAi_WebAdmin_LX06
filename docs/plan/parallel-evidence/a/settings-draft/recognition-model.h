/* A08 isolated candidate. No production registration or transport permission. */
#ifndef LX06_RECOGNITION_MODEL_H
#define LX06_RECOGNITION_MODEL_H
#ifndef LX06_RECOGNITION_MODEL_FIXTURE
#error "A08 model chain is an isolated candidate"
#endif
#include "recognition-policy.h"
#include "parameter-preparation.h"
#include "system-clock.h"
#define RM_CONNECTIONS 16
#define RM_INTENTS 16
#define RM_BYTES 8192
enum { RM_EMBEDDING=1, RM_CHAT, RM_LOCAL };
enum { RM_INTENT=0, RM_EXTRACT, RM_UNDERSTAND };
/* These are projections of the SAME owner mapping, not another registry.
 * The declaration's mapping must equal plan; scopes are owner-authorized.
 * Scalar preparation retains its original string carrier; the model boundary
 * validates the declared string/int/bool/enum type before that projection.
 * Lists/flow/date still require their retained typed source composition. */
#ifdef LX06_RECOGNITION_FLOW_FIXTURE
#if !defined(LX06_INTERACTIVE_FLOW_FIXTURE) || !defined(LX06_ROSTER_SELECTION_FIXTURE)
#error "model flow requires original typed flow and retained settings owners"
#endif
#include "app-extension-objects.h"
#include "object_flow.h"
struct rm_flow_source;
enum { RM_MAPPING_OP=0, RM_MAPPING_FLOW=1 };
#endif
struct rm_binding { const char *intent; unsigned scopes; struct pp_plan plan;
#ifdef LX06_RECOGNITION_FLOW_FIXTURE
    int mapping_kind;
    const struct rm_flow_source *flow; /* explicit original flow source; never an op */
#endif
    const char *prompt_override; /* resolved from the owner's same settings */
    unsigned deferred_date_fields; /* owner opt-in: frozen trusted clock and unique supported date evidence */
#ifdef LX06_ROSTER_SELECTION_FIXTURE
    const struct rs_source *roster; /* original source, retained by rm_load */
#endif
};
struct rm_registry_input {
    const char *script, *declaration;
    const struct rm_binding *bindings;
    size_t count;
#ifdef LX06_RECOGNITION_EFFECTIVE_FIXTURE
    struct ext_settings_view *source; /* same original retained declaration; never a parallel JSON input */
#endif
};
struct rm_connection {
    char id[65], script[65], prompt[1025];
    /* Retain the configured target, never resolve/read credential contents.
     * The invocation owner must not reopen mutable configuration mid-call. */
    char url[2049], model[2049], credential_ref[2049];
    int credential_null;
    int type, enabled, capabilities, priority, timeout;
    double threshold, margin;
};
struct rm_intent {
    char id[65], prompt[1025];
    int token, examples, fields, allow;
    unsigned scopes, intents, extracts;
    struct pp_plan plan;
    unsigned deferred_date_fields;
#ifdef LX06_RECOGNITION_FLOW_FIXTURE
    int mapping_kind;
    struct rm_flow_source *flow; /* owned retained view; original eo owner is borrowed */
#endif
#ifdef LX06_ROSTER_SELECTION_FIXTURE
    struct rs_source *roster; /* owned copy of the original captured source */
    unsigned list_fields;
#endif
};
struct rm_result {
    int intent, connection, other;
    unsigned present, deferred_dates;
#ifdef LX06_ROSTER_SELECTION_FIXTURE
    unsigned names_present;
    size_t names_count;
    char names[RS_ROWS][257];
    char names_span[513];
#endif
    char values[PP_FIELDS][257];
    char discarded[RM_BYTES+1]; /* JSON array of names, never discarded values */
};
struct rm_chain;
/* Owner adapter contract within the original TU. No CLI/endpoint is invented.
 * invoke must use its existing cancelable invocation with the supplied absolute
 * monotonic deadline. It must not retain buffers. Returning late always fails.
 * available returns exactly 1 only for an installed, logged-in local script
 * explicitly declaring structured support (or a supported direct adapter).
 * current checks the retained source/config version/epoch; never reads secrets.
 * Callbacks may cancel/revoke/reenter, but cannot free/mutate borrowed inputs.
 * Binding this seam to runtime/model-adapter is an external owner dependency. */
struct rm_io {
    uint64_t (*now)(void *);
    int (*current)(void *,uint64_t,uint64_t);
    int (*available)(void *,const struct rm_connection *);
    int (*invoke)(void *,const struct rm_connection *,const char *,const char *,
                  unsigned,uint64_t,char [RM_BYTES+1],size_t *);
    void (*cancel)(void *,const char *);
    void *context;
    /* Optional explicit FINAL status check. The owner has closed its reader;
     * timeout/deadline spend this text's existing absolute operation budget.
     * It never runs from available/ready and must honor cancel(request_id). */
    int (*refresh)(void *,const struct rm_connection *,const char *,unsigned,uint64_t);
    /* Borrow the serialized adapter/event-loop owner's continuous clock state.
     * It outlives each one-FINAL chain; NULL always serializes untrusted time.
     * Never reset it for a new chain or derive wall time from monotonic now. */
    struct lx06_system_clock *reference_clock;
};
struct rm_chain {
    struct rm_connection connections[RM_CONNECTIONS];
    struct rm_intent model_intents[RM_INTENTS];
    int connections_count, intents_count, enabled;
    int intent_order[RM_CONNECTIONS], extract_order[RM_CONNECTIONS], ni, ne;
    char declaration[RM_BYTES+1]; xz_json_doc doc;
    struct rm_io io;
    uint64_t epoch, revision, serial, last_text, deadline, last_clock;
    uint64_t text_id; /* owner FINAL identity; unique reply gets a new identity */
    unsigned reply_fields;
    int (*before_invoke)(void *);
    void *before_context;
    int (*source_current)(void *); void *source_context;
    unsigned tried[3],refreshed,refresh_ok; /* once per connection and FINAL */
    int busy, canceled, active, selected, reply_used, running, prepared;
    char request_id[96];
    char final_text[RM_BYTES+1];
    struct rm_result result;
#ifdef LX06_RECOGNITION_EFFECTIVE_FIXTURE
    struct rm_effective_source *effective_sources[RM_INTENTS];
    size_t effective_count;
#endif
#ifdef LX06_RECOGNITION_FLOW_FIXTURE
    unsigned flow_missing;
    int flow_reply_started,flow_selected;
#endif
    struct pp_plan prepared_plan; /* exact original pp result, including its local prompt */
};
#ifdef LX06_RECOGNITION_EFFECTIVE_FIXTURE
static void rm_effective_close(struct rm_chain *);
static int rm_effective_live(struct rm_chain *);
#endif
#ifdef LX06_RECOGNITION_FLOW_FIXTURE
static void rm_flow_close(struct rm_flow_source *);
static int rm_flow_current(struct rm_flow_source *);
static int rm_flow_binding(struct rm_flow_source *,struct rm_binding *);
static int rm_flow_roster_same(const struct rs_source *,const struct rs_source *);
static struct rm_flow_source *rm_flow_open(struct eo_saved_source *,const char *,const char *,const char *,unsigned);
static struct rm_flow_source *rm_flow_retain(const struct rm_flow_source *);
static int rm_flow_mapping(const xz_json_doc *,int,const struct rm_flow_source *,const struct pp_plan *);
enum { RM_FLOW_READY=0, RM_FLOW_NEEDS_REPLY=1, RM_FLOW_INVALID=-1 };
static int rm_flow_prepare(struct rm_chain *,br_object_flow *);
static unsigned rm_flow_reply_fields(struct rm_chain *);
static int rm_flow_reply_begin(struct rm_chain *,int *);
static int rm_flow_reply(struct rm_chain *,br_object_flow *,int,const char *,const struct rec_channel *);
#endif
static int rm_load(struct rm_chain *,const char *,const char *,
                   const struct rm_binding *,size_t,const struct rm_io *,uint64_t,uint64_t);
static int rm_ready(void *,int,const struct rec_channel *);
static int rm_final_declared(void *,int,const struct rec_channel *);
static int rm_ready_for(void *,int,const char *,const struct rec_channel *);
static int rm_recognize(struct rm_chain *,int,const char *,const char *,const struct rec_channel *);
static int rm_recognize_subset(struct rm_chain *,int,const char *,const char *,const struct rec_channel *,unsigned);
static int rm_load_registry(struct rm_chain *,const char *,const struct rm_registry_input *,size_t,
                           const struct rm_io *,uint64_t,uint64_t);
static void rm_cancel(struct rm_chain *);
static int rm_delivery(struct rm_chain *,const char *,const char *,uint64_t,struct wt1_dispatch *,int *);
static int rm_prepare(struct rm_chain *,struct pp_request *,const char *,const char *,
                      uint64_t,pp_current,pp_validate,void *);
#endif
