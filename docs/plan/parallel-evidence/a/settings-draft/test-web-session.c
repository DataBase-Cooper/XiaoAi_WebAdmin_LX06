/* Only synthetic session values in private TMP. No login/logout API. */
#include <assert.h>
#include <dirent.h>
static struct web_session_gate sg;
static int sg_mode,sg_calls;
static void sg_write(const char *text) {
    FILE *f=fopen(SESSFILE,"w");assert(f);
    assert(fputs(text,f)>=0);assert(!fclose(f));
}
static int sg_dependency(void *ctx) {
    (void)ctx;sg_calls++;
    switch(sg_mode) {
    case 1:sg_write("offline-session-b\n");break;
    case 2:return -7;
    case 3:(void)web_session_gate_current(&sg);break;
    case 4:web_session_gate_end(&sg);break;
    case 5:
        web_session_gate_end(&sg);
        assert(web_session_gate_begin(&sg,"webd=offline-session-b",NULL,NULL)==-1);
        break;
    default:break;
    }
    return 0;
}
void session_test_init(void) { web_session_gate_end(&sg);sg_mode=sg_calls=0; }
int session_test_begin(const char *cookie,int mode) {
    sg_mode=mode;return web_session_gate_begin(&sg,cookie,sg_dependency,NULL);
}
int session_test_current(void) { return web_session_gate_current(&sg); }
int session_test_preserve_errno(void) {
    int saved=errno;errno=ERANGE;
    int rc=web_session_gate_current(&sg),kept=errno==ERANGE;
    errno=saved;return kept?rc:-99;
}
void session_test_end(void) { web_session_gate_end(&sg); }
int session_test_calls(void) { return sg_calls; }
int session_test_erased(void) {
    for(size_t i=0;i<sizeof(sg.cookie);i++) if(sg.cookie[i]) return 0;
    return !sg.active&&!sg.checking&&!sg.dependency&&!sg.context;
}
#ifdef WEB_SESSION_MAIN
static int sg_fds(void) {
    DIR *d=opendir("/proc/self/fd");assert(d);int n=0;
    while(readdir(d)) n++;
    assert(!closedir(d));return n;
}
int main(void) {
    int before=sg_fds();
    for(int round=0;round<100;round++) {
        for(int mode=0;mode<=5;mode++) {
            session_test_init();sg_write("offline-session-a\noffline-session-b\n");
            assert(!session_test_begin("other=x; webd=offline-session-a",mode));
            assert(session_test_current()==(mode?-1:0));
            if(mode) {
                sg_write("offline-session-a\n");
                assert(session_test_current()==-1);assert(sg_calls==1);
            }
            session_test_end();assert(session_test_erased());
        }
        assert(sg_fds()==before);
    }
    puts("session gates: 600 scopes, fd stable, private snapshots erased");return 0;
}
#endif
