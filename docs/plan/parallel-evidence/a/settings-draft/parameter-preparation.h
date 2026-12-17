/* Private scalar preparation object, not a script/IPC schema or permission. */
#ifndef LX06_PARAMETER_PREPARATION_DRAFT_H
#define LX06_PARAMETER_PREPARATION_DRAFT_H
#ifndef LX06_PARAMETER_PREPARATION_FIXTURE
#error "parameter preparation is fixture-only"
#endif
#include "declaration-expression.h"
#include "dispatch-draft.h"
#define PP_FIELDS 8 /* private host budgets; no approved production capacity */
#define PP_ARGS CFG_ARGS
#ifdef LX06_ROSTER_SELECTION_FIXTURE
#include "roster-selection.h"
#endif
enum { PP_EMPTY=0, PP_READY, PP_NEEDS_REPLY, PP_CONSUMED, PP_FAILED };
/* Private scalar tags preserve original declaration/rs_cell types. Zero is
 * the existing text carrier; no online JSON type is inferred from bytes. */
enum { PP_SCALAR_UNDECLARED=0, PP_SCALAR_STRING=1, PP_SCALAR_INT=2, PP_SCALAR_BOOL=3 };
struct pp_field {
    char name[17];
    int captured, completion, required, has_default;
    int scalar_type;
    char default_value[257];
};
struct pp_arg {
    char key[81];
    int field; /* -1 = explicit constant, otherwise index in this plan */
    int required, has_default;
    int scalar_type; /* explicit target type, including raw CTL constants */
    char constant[257], default_value[257];
};
/* A projection of ONE selected mapping from the owner's same effective
 * object. No parser, candidate arbitration or business-name inference here.
 * captured names are the selected B's inventory, including condition-only
 * fields. Missing names require explicit completion. No other B is borrowed. */
struct pp_plan {
    char script[65], app[81], op[81];
    int index, line, branch;
    size_t fields, args;
    struct pp_field field[PP_FIELDS];
    struct pp_arg arg[PP_ARGS];
    char prompt[257]; /* one combined owner prompt; no audio in this slice */
};
struct pp_values {
    char app[81], op[81];
    size_t count;
    struct decl_expr_param params[PP_ARGS];
    int scalar_types[PP_ARGS]; /* parallel to params; originals remain raw text */
    unsigned missing_fields, missing_args;
};
struct pp_request;
/* Owner checks the retained settings/source, selected mapping and epoch.
 * validate must check the WHOLE plan (including unused defaults/constants)
 * against current caps/types/permissions, plus all provided values. Scalar tags
 * preserve declaration types; consumers must strictly validate raw int/bool
 * JSON before encoding, without rewriting captured text or guessing a type.
 * complete
 * is zero for a pending partial request, one before export. Fail closed when
 * schema/caps are unavailable. No second caps validator lives in this object.
 * Both callbacks are synchronous; may cancel, must not dispose/mutate inputs. */
typedef int (*pp_current)(void *, const struct wt1_dispatch *, int);
typedef int (*pp_validate)(void *, const struct pp_plan *, const struct pp_values *, int);
struct pp_request {
    struct pp_plan plan;
    struct wt1_dispatch hit;
    struct pp_values values;
    pp_current current;
    pp_validate validate;
    void *context;
    int state, busy, canceled;
    /* Same request's retained values, never borrowed from another command. */
    char field_values[PP_FIELDS][257];
    int reply_started;
#ifdef LX06_ROSTER_SELECTION_FIXTURE
    struct rs_source *roster; /* owned original settings view, closed with request */
    struct rs_target row_target;
    struct rs_values rows;
    struct rs_values row_reply;
    int row_reply_ready;
    int model_names_present;
    size_t model_names_count;
    char model_names[RS_ROWS][257];
    char model_names_span[513];
    int row_status;
    int row_failure;
    char row_notice[1025]; /* bounded failure/selection text, never dispatch data */
#endif
};
/* Caller zero-initializes/disposes request; never reuse an active object.
 * start snapshots all pointer-free declarations/hit before entering callbacks.
 * Failure erases data; no partial params are exportable. No matching occurs. */
static int pp_start(struct pp_request *, const struct pp_plan *,
                    const struct wt1_dispatch *, int, pp_current, pp_validate, void *);
static int pp_start_mapped(struct pp_request *,const struct pp_plan *,const struct wt1_dispatch *,int,
    pp_current,pp_validate,void *,const char [PP_FIELDS][17]);
static int pp_export(struct pp_request *, const struct wt1_dispatch *, struct pp_values *);
static void pp_cancel(struct pp_request *);
static int pp_dispose(struct pp_request *);
#ifdef LX06_ROSTER_SELECTION_FIXTURE
static int pp_start_rows(struct pp_request *,const struct pp_plan *,const struct wt1_dispatch *,int,
    pp_current,pp_validate,void *,const char *,const char *,const char *);
/* Local typed output only. The existing scalar export refuses array values;
 * online capability validation remains with the original execution owner. */
static int pp_rows_view(struct pp_request *,struct rs_values *);
#ifdef LX06_PARAMETER_COMPLETION_FIXTURE
/* Borrow the original A09 view/open description; never reopen its pathname. */
static int pp_start_rows_retained(struct pp_request *,const struct pp_plan *,const struct wt1_dispatch *,int,
    pp_current,pp_validate,void *,const struct rs_source *,const struct rs_target *);
static int pp_start_rows_retained_mapped(struct pp_request *,const struct pp_plan *,const struct wt1_dispatch *,int,
    pp_current,pp_validate,void *,const struct rs_source *,const struct rs_target *,const char [PP_FIELDS][17]);
#endif
/* Private local consumer boundary. Arrays require the execution owner's
 * explicit typed caps check; no online frame or scalar coercion is added. */
typedef int (*pp_rows_validate)(void *,const struct pp_plan *,const struct pp_values *,const struct rs_values *);
static int pp_export_typed(struct pp_request *,const struct wt1_dispatch *,struct pp_values *,
    struct rs_values *,pp_rows_validate,void *);
static int pp_start_rows_target(struct pp_request *,const struct pp_plan *,const struct wt1_dispatch *,int,
    pp_current,pp_validate,void *,const char *,const char *,const char *,const struct rs_target *);
#endif
#endif
