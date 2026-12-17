/* Exercise the actual NS publication path using isolated session files. */
#include "processed-mic-tap.c"
#include <assert.h>

static int holder=-1, release_on_probe, change_epoch, delay_ms, published;
int __real_flock(int fd,int operation);
int __wrap_flock(int fd,int operation) {
    int rc=__real_flock(fd,operation);
    if(rc && errno==EWOULDBLOCK && release_on_probe && (operation & LOCK_SH)) {
        release_on_probe=0;
        if(change_epoch) assert(!lx06_idle_epoch_changed(holder));
        close(holder); holder=-1;
        if(delay_ms) usleep((unsigned)delay_ms*1000);
        errno=EWOULDBLOCK;
    }
    return rc;
}
void lx06_native_audio_epoch(const void *pcm,const unsigned char source[16],
                             const unsigned char idle[16],uint64_t first,uint64_t time) {
    (void)pcm;(void)source;(void)idle;(void)first;(void)time;
    ++published;
}
int main(void) {
    unsigned char frame[LX06_WAKE_FRAME_BYTES]={0};
    assert(!lx06_idle_epoch_snapshot(frame+LX06_WAKE_FRAME_IDLE));
    put_le(frame+LX06_WAKE_FRAME_AVAILABLE,lx06_idle_epoch_now_ms(),8);
    holder=lx06_session_take_idle(); assert(holder>=0);
    assert(ns_publish(frame,sizeof(frame),NULL)<0 && !published);
    release_on_probe=1;
    assert(!ns_publish(frame,sizeof(frame),NULL) && published==1 && ns_recovered==1);
    holder=lx06_session_take_idle(); assert(holder>=0);
    release_on_probe=change_epoch=1;
    assert(ns_publish(frame,sizeof(frame),NULL)<0 && published==1 && ns_epoch==1);
    assert(!lx06_idle_epoch_snapshot(frame+LX06_WAKE_FRAME_IDLE));
    put_le(frame+LX06_WAKE_FRAME_AVAILABLE,lx06_idle_epoch_now_ms()-180,8);
    holder=lx06_session_take_idle(); assert(holder>=0);
    release_on_probe=1; change_epoch=0; delay_ms=35;
    assert(ns_publish(frame,sizeof(frame),NULL)<0 && published==1 && ns_stale==1);
    return 0;
}
