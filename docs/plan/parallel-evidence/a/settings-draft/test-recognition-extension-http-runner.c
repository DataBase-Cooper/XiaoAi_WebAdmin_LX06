/* Original action/route/session/transport only; native save is a callback stub.
 * Full Python->native joint owner is exercised separately, without sanitizer. */
#include "test-recognition-joint-http.c"
#include <assert.h>
#include <dirent.h>
static int er_kind,er_calls;
static int er_fds(void) {
    DIR *d=opendir("/proc/self/fd");assert(d);int n=0;while(readdir(d))n++;
    assert(!closedir(d));return n;
}
static int er_service(int operation,const char *body,size_t length,char *out,size_t capacity,void *ctx) {
    (void)ctx;
    assert(operation==2&&length&&body&&capacity>32&&!ctl_http_request_gate(jh_request));
    er_calls++;
    assert(jh_begin("webd=fixture-native",er_service)==-1);
    assert(jh_attach(-1,2)==-1);assert(ea_configure(ea_script,"target.sh")==-1);
    ea_end();assert(ea_script>=0); /* Reentrant end cannot retire borrowed schema. */
    if(er_kind==1)return -1;
    if(er_kind>=2)jh_cancel(er_kind-1);
    strcpy(out,"{\"fixture_only\":true,\"rc\":2}");return 0;
}
int main(void) {
    char file[]="/tmp/lx06-extension-schema-XXXXXX";
    /* Keep one pathname while configure checks the actual script type/links. */
    int script=mkstemp(file);assert(script>=0);
    const char schema[]="# LX06-EXTENSION-BEGIN\n# {\"version\":1,\"title\":\"Fixture\",\"fields\":[{\"name\":\"edit\",\"label\":\"Edit\",\"type\":\"textarea\"}],\"actions\":[{\"id\":\"fixture_save\",\"label\":\"Save\",\"fields\":[\"edit\"]}]}\n# LX06-EXTENSION-END\nexit 2\n";
    assert(write(script,schema,sizeof(schema)-1)==(ssize_t)sizeof(schema)-1);
    int before=er_fds();
    for(int round=0;round<20;round++)for(int kind=0;kind<7;kind++) {
        FILE *sessions=fopen(SESSFILE,"w");assert(sessions);fputs("fixture-native\n",sessions);assert(!fclose(sessions));
        assert(!jh_begin("webd=fixture-native",er_service));assert(!ea_configure(script,"target.sh"));
        int pair[2];assert(!socketpair(AF_UNIX,SOCK_STREAM,0,pair));assert(!jh_attach(pair[0],2));
        er_kind=kind;er_calls=0;jh_config(kind?0:EINTR,kind?0:3,0);
        const char body[]="{\"name\":\"target.sh\",\"action\":\"fixture_save\",\"values\":{\"edit\":\"{}\"}}";
        char request[2048];int n=snprintf(request,sizeof(request),"POST /api/apps/extension/action HTTP/1.1\r\nCookie: webd=fixture-native\r\nContent-Type: application/json\r\nContent-Length: %zu\r\n\r\n%s",sizeof(body)-1,body);
        assert(write(pair[1],request,n)==n);jh_receive();if(kind==3)assert(!close(pair[0]));
        char response[2048];ssize_t got=read(pair[1],response,sizeof(response)-1);assert(got>0);response[got]=0;
        assert(strstr(response,kind?"503 Service Unavailable":"200 OK"));
        assert(er_calls==1&&ea_calls==1&&ea_validations==1&&!ea_backend&&!jh_errors);
        assert(conns[0].fd==-1&&!conns[0].buf&&!web_conn_owners[0].borrowed&&!web_conn_owners[0].slot.active);
        close(pair[1]);jh_end();ea_end();assert(er_fds()==before);
    }
    close(script);assert(!unlink(file));
    puts("extension transport rounds=20 cases=140; original action/route/session/sender; save_callback_stub=1 fd_stable=1 legacy_backend=0");
    return 0;
}
