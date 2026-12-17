/* Private HOST composition. No Wire tag or execution permission. Include the
 * implementation after the original model, source, entry and router owners.
 * The entry/router and original eo_saved_source outlive any admitted flow run;
 * dispose only after that original run has drained and retired. A close request
 * from a typed current/sink callback cancels but retains the borrowed owner;
 * retry the original close explicitly after the outer call returns. Callbacks
 * may cancel/reenter but may not free or mutate their borrowed input storage. */
#ifndef LX06_RECOGNITION_FLOW_DELIVERY_H
#define LX06_RECOGNITION_FLOW_DELIVERY_H
#ifndef LX06_RECOGNITION_FLOW_FIXTURE
#error "typed model flow delivery requires the original flow fixture"
#endif
struct rec_model_window;
struct rec_flow_delivery {
    br_object_flow object; /* fixed final address: never assign/copy this struct */
    struct rm_flow_source *retained;
    uint64_t owner,epoch;
    char script[65],source[9],text[513],intent[65],name[129];
    int ready,waiting,consumed,canceled;
    int (*current)(void *,const struct rec_flow_delivery *);
    int (*sink)(void *,struct rec_flow_delivery *);
    void *context;
};
typedef int (*rec_flow_current)(void *,const struct rec_flow_delivery *);
typedef int (*rec_flow_sink)(void *,struct rec_flow_delivery *);
static int rec_flow_source_run(struct eo_saved_source *,ctl_writer_mutation,void *,ctl_owner_gate,void *,int *);
static int rec_flow_bind_retained(struct rm_chain *,const struct bound_source *);
static int rec_flow_bind_roster(struct rm_chain *,int,const struct bound_source *);
static int rec_model_bind_flow(struct rec_model_window *,rec_flow_current,rec_flow_sink,void *);
static int rec_model_flow_prepare(struct rec_model_window *,const char *,const char *,uint64_t);
static int rec_model_flow_current(struct rec_model_window *);
static int rec_model_flow_check(struct rec_model_window *);
static int rec_model_flow_take(struct rec_model_window *,uint64_t,uint64_t);
static int rec_model_flow_take_gated(struct rec_model_window *,uint64_t,uint64_t,ctl_owner_gate,void *);
static void rec_model_flow_cancel(struct rec_model_window *);
static void rec_model_flow_dispose(struct rec_model_window *);
#endif
