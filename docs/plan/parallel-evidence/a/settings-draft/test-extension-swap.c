/* HOST ONLY. Error receipts may precede or follow the real rename. */
#ifndef LX06_RECOGNITION_EXTENSION_SWAP_FIXTURE
#error "extension cache transition test is fixture-only"
#endif
static int rxtt_fault,rxtt_moves;
static int rxtt_rename(int from,const char *src,int to,const char *dst) {
    int nth=++rxtt_moves;
    if(rxtt_fault==nth) {errno=EIO;return -1;}
    int rc=renameat(from,src,to,dst);
    if(rxtt_fault==10+nth) {errno=EIO;return -1;}
    return rc;
}
#include "swap-scope.generated.h"
int rxtt_consume(const struct rec_extension_cache *cache,rec_extension_swap_observer observe,
        void *ctx,struct rec_extension_swap_receipt *receipt) {
    return rec_extension_swap_consume(cache,observe,ctx,receipt);
}
int rxtt_current(const struct rec_extension_swap *view) {return rxt_current(view);}
int rxtt_active(void) {return !!rxt_active;}
int rxtt_move_count(void) {return rxtt_moves;}
void rxtt_config(int fault) {assert(!rxt_active);rxtt_fault=fault;rxtt_moves=0;}
#ifdef REC_EXTENSION_EXCHANGE_RUNNER
static int rxtt_native(const struct rec_extension_swap *v,void *ctx) {
    (void)ctx;
    assert(!v->current(v)&&!v->cache->current(v->cache));
    struct stat st;
    if(v->fd>=0)
        assert(!fstatat(v->dir,"dynamic.json",&st,AT_SYMLINK_NOFOLLOW)&&st.st_uid==v->cache->running->job->uid);
    else assert(fstatat(v->dir,"dynamic.json",&st,AT_SYMLINK_NOFOLLOW)&&errno==ENOENT);
    assert(faccessat(v->dir,"input.json",F_OK,0)<0&&errno==ENOENT);
    puts(v->fd>=0?"cache_transition_native=1 held_inode=1 input_published=0":
        "cache_seed_native=1 no_catalogue_promotion=1 input_published=0");return 0;
}
static void rxtt_native_stage(const struct rec_extension_cache *v) {
    int old=!!rec_extension_handoff_active->cache.snapshot.present;
    struct rec_extension_swap_receipt r={0};rxtt_config(0);
    assert(!rec_extension_swap_consume(v,rxtt_native,NULL,&r));
    assert(r.attempted&&r.old_parked==old&&r.new_installed==(v->fd>=0)&&r.entered&&r.restored&&
        !r.current_failed&&!r.restore_failed&&!r.uncertain);
    assert(rxtt_moves==2*(old+(v->fd>=0)));
    assert(!v->current(v));
}
#endif
