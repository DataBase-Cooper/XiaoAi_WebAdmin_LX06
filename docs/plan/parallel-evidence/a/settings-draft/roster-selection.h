/* Owned composition of original extension/settings and preparation objects.
 * No settings writer, second declaration parser, capability or dispatch sink. */
#ifndef LX06_ROSTER_SELECTION_H
#define LX06_ROSTER_SELECTION_H
#include "app-extension.h"
#include "app-extension-options.h"
#include "template-matcher.h"
#define RS_FIELDS 8
#define RS_ROWS 16
#define RS_BYTES 2048
enum rs_status { RS_READY=0, RS_ASK=1, RS_INVALID=-1, RS_UNKNOWN=-2,
                 RS_AMBIGUOUS=-3, RS_DUPLICATE=-4, RS_LIMIT=-5, RS_STALE=-6 };
enum rs_type { RS_STRING=1, RS_INT, RS_BOOL };
struct rs_cell { char key[81],value[257],kind[16]; int type; };
struct rs_object { char id[33]; size_t count; struct rs_cell fields[RS_FIELDS]; };
struct rs_values {
    int array; char target[81]; size_t count;
    struct rs_object rows[RS_ROWS];
    char unknown[513];
    char choices[2049];
};
struct rs_source {
    struct ext_settings_view saved;
    char binding[33],slot[17]; int binding_token,slot_token,repeat;
};
/* A target from the owner's already declared plan, not execution permission. */
struct rs_target {char kind[16],app[81],op[81],flow[81],step[81];};
static int rs_open(struct rs_source *,const char *,const char *,const char *);
static void rs_close(struct rs_source *);
static int rs_select(struct rs_source *,const char *,struct rs_values *);
/* Private typed selector: names remain distinct decoded items. */
static int rs_select_items(struct rs_source *,const char *,const char *const *,size_t,struct rs_values *);
static int rs_retain(struct rs_source *,const struct rs_source *);
static int rs_json(const struct rs_values *,char[RS_BYTES+1]);
#endif
