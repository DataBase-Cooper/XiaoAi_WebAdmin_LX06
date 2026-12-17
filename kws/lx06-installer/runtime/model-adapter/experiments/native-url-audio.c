/* Isolated URL -> incremental MP3 -> owned WAV RESEARCH candidate.
 * Not used by model-audio, the firmware, an account script or a stock player.
 * Default stdin is one <=4096-byte ASCII HTTP(S) URL, without a newline. It
 * must arrive over a private pipe; never put a signed URL in argv or logs.
 * --decode-stdin and --runtime-check are network-free fixture entry points.
 *
 * Reuses the vendored minimp3 decoder and MODEL_AUDIO_READY_FD's byte-1
 * contract. Only real PCM accepted by stdout marks readiness. This executable
 * owns its one libcurl transfer and stdout; cancellation never invokes ubus,
 * the official player, SDK, a shell, or another process. No child is spawned.
 *
 * Compressed window: 8192 bytes (+ libcurl's requested 8192-byte receive
 * buffer). Total MP3 <=512KiB, decoded audio <=30s; no compressed/PCM file.
 * HTTP must be 200 with Content-Length or chunked framing. Success requires
 * libcurl's verified transfer completion AND exact MP3 frame completion.
 * A frame-aligned malicious truncation cannot be distinguished from another
 * valid MP3 without an authenticated expected length; no such claim is made.
 */
#define _GNU_SOURCE
#define MINIMP3_IMPLEMENTATION
#define MINIMP3_ONLY_MP3
#define MINIMP3_NO_SIMD
#include "../vendor/minimp3/minimp3.h"
#include "../vendor/curl/curl.h"
#include <ctype.h>
#include <dlfcn.h>
#include <errno.h>
#include <fcntl.h>
#include <limits.h>
#include <poll.h>
#include <signal.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <strings.h>
#include <sys/resource.h>
#include <sys/stat.h>
#include <time.h>
#include <unistd.h>

#ifndef NATIVE_URL_TRANSFER_MS
#define NATIVE_URL_TRANSFER_MS 20000
#endif
#ifndef NATIVE_URL_OUTPUT_MS
#define NATIVE_URL_OUTPUT_MS 1000
#endif
#define URL_MAX 4096u
#define MP3_MAX (512u * 1024u)
#define WINDOW 8192u
#define MAX_SECONDS 30u
#if defined(__arm__)
typedef struct stat64 FileStat;
extern int __fxstat64(int,int,struct stat64*);
#define FD_STAT(fd,st) __fxstat64(3,(fd),(st))
#else
typedef struct stat FileStat;
#define FD_STAT(fd,st) fstat((fd),(st))
#endif

static volatile sig_atomic_t cancelled;
static void cancel_signal(int number) { (void)number; cancelled=1; }
static int64_t now_ms(void) {
    struct timespec t={0};
    if(clock_gettime(CLOCK_MONOTONIC,&t))return 0;
    return (int64_t)t.tv_sec*1000+t.tv_nsec/1000000;
}
static void wipe(void *memory,size_t bytes) {
    volatile unsigned char *p=memory;while(bytes--)*p++=0;
}
static int wait_fd(int fd,short events,int64_t deadline) {
    while(!cancelled) {
        int64_t left=deadline-now_ms();if(left<=0)return 0;
        struct pollfd item={fd,events,0};
        int rc=poll(&item,1,left>50?50:(int)left);
        if(rc<0){if(errno==EINTR)continue;return 0;}
        if(rc&&item.revents&events)return 1;
        if(rc&&(events&POLLIN)&&(item.revents&POLLHUP))return 1; /* Read EOF. */
        if(rc&&item.revents&(POLLERR|POLLHUP|POLLNVAL))return 0;
    }
    return 0;
}

struct stream {
    mp3dec_t decoder;
    unsigned char bytes[WINDOW];
    size_t used,total,samples,pcm_bytes;
    int rate,channels,prefix_done,ready_fd,ready_sent;
    int error;
    int64_t deadline,began_ms,first_body_ms,first_pcm_ms;
};
static int bounded_write(int fd,const void *data,size_t size,int64_t deadline) {
    const unsigned char *at=data;
    while(size&&!cancelled&&now_ms()<deadline) {
        ssize_t n=write(fd,at,size);
        if(n>0){at+=n;size-=(size_t)n;continue;}
        if(n<0&&errno==EINTR)continue;
        if(n<0&&(errno==EAGAIN||errno==EWOULDBLOCK)&&wait_fd(fd,POLLOUT,deadline))continue;
        return -1;
    }
    return size?-1:0;
}
static int mark_ready(struct stream *s) {
    if(s->ready_sent)return 0;
    s->ready_sent=1;
    if(s->ready_fd<0)return 0;
    unsigned char one=1;
    int result=bounded_write(s->ready_fd,&one,1,now_ms()+100);
    close(s->ready_fd);s->ready_fd=-1;return result;
}
static int output(struct stream *s,const void *data,size_t size,int pcm) {
    const unsigned char *at=data;
    int64_t deadline=now_ms()+NATIVE_URL_OUTPUT_MS;
    if(deadline>s->deadline)deadline=s->deadline;
    while(size&&!cancelled&&now_ms()<deadline) {
        ssize_t n=write(STDOUT_FILENO,at,size);
        if(n>0) {
            at+=n;size-=(size_t)n;
            if(pcm) {
                s->pcm_bytes+=(size_t)n;
                if(s->pcm_bytes>=2&&!s->first_pcm_ms)s->first_pcm_ms=now_ms();
                if(s->pcm_bytes>=2&&mark_ready(s))return -1;
            }
            continue;
        }
        if(n<0&&errno==EINTR)continue;
        if(n<0&&(errno==EAGAIN||errno==EWOULDBLOCK)&&wait_fd(STDOUT_FILENO,POLLOUT,deadline))continue;
        return -1;
    }
    return size?-1:0;
}
static void little(unsigned char *p,unsigned v,int n) {
    while(n--){*p++=(unsigned char)v;v>>=8;}
}
static int wave_header(struct stream *s) {
    unsigned char h[44]={0};
    memcpy(h,"RIFF",4);little(h+4,0x7ffff000u+36u,4);memcpy(h+8,"WAVEfmt ",8);
    little(h+16,16,4);little(h+20,1,2);little(h+22,(unsigned)s->channels,2);
    little(h+24,(unsigned)s->rate,4);little(h+28,(unsigned)(s->rate*s->channels*2),4);
    little(h+32,(unsigned)s->channels*2u,2);little(h+34,16,2);
    memcpy(h+36,"data",4);little(h+40,0x7ffff000u,4);
    return output(s,h,sizeof(h),0);
}
static void consume(struct stream *s,size_t n) {
    s->used-=n;memmove(s->bytes,s->bytes+n,s->used);
}
static int decode_available(struct stream *s,int eof) {
    if(!s->prefix_done) {
        if(s->used<3)return eof?-1:0;
        if(!memcmp(s->bytes,"ID3",3)) {
            if(s->used<10)return eof?-1:0;
            const unsigned char *b=s->bytes;
            if(b[3]<2||b[3]>4||b[4]==255||((b[6]|b[7]|b[8]|b[9])&128))return -1;
            size_t tag=10u+((size_t)b[6]<<21)+((size_t)b[7]<<14)+((size_t)b[8]<<7)+b[9];
            if(b[3]==4&&(b[5]&16))tag+=10;
            if(tag>4096)return -1;
            if(s->used<tag)return eof?-1:0;
            consume(s,tag);
        }
        s->prefix_done=1;
    }
    while(s->used>=4&&!cancelled&&now_ms()<s->deadline) {
        if(!hdr_valid(s->bytes)||HDR_IS_FREE_FORMAT(s->bytes)||HDR_GET_LAYER(s->bytes)!=1)return -1;
        int bytes=hdr_frame_bytes(s->bytes,0)+hdr_padding(s->bytes);
        if(bytes<4||bytes>MAX_FREE_FORMAT_FRAME_SIZE)return -1;
        if(s->used<(size_t)bytes)return eof?-1:0;
        mp3d_sample_t pcm[MINIMP3_MAX_SAMPLES_PER_FRAME];
        mp3dec_frame_info_t info;
        int count=mp3dec_decode_frame(&s->decoder,s->bytes,bytes,pcm,&info);
        if(info.frame_bytes!=bytes)return -1;
        if(count) {
            if(info.channels<1||info.channels>2||info.hz<8000||info.hz>48000)return -1;
            if(!s->rate) {
                s->rate=info.hz;s->channels=info.channels;
                if(wave_header(s))return -1;
            }
            if(info.hz!=s->rate||info.channels!=s->channels||
               (size_t)count>(size_t)s->rate*MAX_SECONDS-s->samples)return -1;
            s->samples+=(size_t)count;
            if(output(s,pcm,(size_t)count*(size_t)s->channels*sizeof(*pcm),1))return -1;
        }
        consume(s,(size_t)bytes);
    }
    if(cancelled||now_ms()>=s->deadline)return -1;
    return eof&&(s->used||!s->samples)?-1:0;
}
static int ingest(struct stream *s,const unsigned char *bytes,size_t size) {
    if(size>MP3_MAX-s->total)return -1;
    s->total+=size;
    while(size&&!cancelled) {
        size_t room=sizeof(s->bytes)-s->used;
        if(!room)return -1;
        size_t n=size<room?size:room;
        memcpy(s->bytes+s->used,bytes,n);s->used+=n;bytes+=n;size-=n;
        if(decode_available(s,0))return -1;
    }
    return cancelled?-1:0;
}
static int ready_open(struct stream *s) {
    const char *value=getenv("MODEL_AUDIO_READY_FD");
    s->ready_fd=-1;if(!value||!*value)return 0;
    char *end=NULL;errno=0;long fd=strtol(value,&end,10);FileStat st;
    if(errno||!end||*end||fd<3||fd>1024||FD_STAT((int)fd,&st)||
       (!S_ISFIFO(st.st_mode)&&!S_ISSOCK(st.st_mode)))return -1;
    int flags=fcntl((int)fd,F_GETFL,0);
    if(flags<0||fcntl((int)fd,F_SETFL,flags|O_NONBLOCK))return -1;
    s->ready_fd=(int)fd;return 0;
}
static int valid_url(const unsigned char *url,size_t size) {
    if(!size||size>URL_MAX)return 0;
    for(size_t i=0;i<size;i++)if(url[i]<=32||url[i]>=127)return 0;
    size_t scheme=size>=8&&!strncasecmp((const char*)url,"https://",8)?8:
                  size>=7&&!strncasecmp((const char*)url,"http://",7)?7:0;
    if(!scheme)return 0;
    size_t end=scheme;while(end<size&&url[end]!='/'&&url[end]!='?'&&url[end]!='#')end++;
    if(end==scheme)return 0;
    for(size_t i=scheme;i<end;i++)if(url[i]=='@'||url[i]=='\\')return 0;
    return memchr(url,'#',size)==NULL;
}
static int read_url(unsigned char *url,size_t *size) {
    *size=0;int64_t deadline=now_ms()+2000;
    while(!cancelled&&wait_fd(STDIN_FILENO,POLLIN,deadline)) {
        ssize_t n=read(STDIN_FILENO,url+*size,URL_MAX+1u-*size);
        if(n<0){if(errno==EINTR)continue;return -1;}
        if(!n){url[*size]=0;return valid_url(url,*size)?0:-1;}
        *size+=(size_t)n;if(*size>URL_MAX)return -1;
    }
    return -1;
}

struct curl_api {
    void *library;
    int global_initialized;
    CURLcode (*global_init)(long);
    void (*global_cleanup)(void);
    curl_version_info_data *(*version_info)(CURLversion);
    CURL *(*easy_init)(void);
    void (*easy_cleanup)(CURL*);
    CURLcode (*easy_setopt)(CURL*,CURLoption,...);
    CURLcode (*easy_getinfo)(CURL*,CURLINFO,...);
    CURLM *(*multi_init)(void);
    CURLMcode (*multi_add_handle)(CURLM*,CURL*);
    CURLMcode (*multi_remove_handle)(CURLM*,CURL*);
    CURLMcode (*multi_perform)(CURLM*,int*);
    CURLMcode (*multi_wait)(CURLM*,struct curl_waitfd*,unsigned,int,int*);
    CURLMsg *(*multi_info_read)(CURLM*,int*);
    CURLMcode (*multi_cleanup)(CURLM*);
};
static struct curl_api api;
static void unload_curl(void) {
    if(api.global_initialized&&api.global_cleanup)api.global_cleanup();
    if(api.library)dlclose(api.library);
    memset(&api,0,sizeof(api));
}
static int load_curl(void) {
    api.library=dlopen("libcurl.so.4",RTLD_NOW|RTLD_LOCAL);if(!api.library)return -1;
#define URL_LOAD(name) do{*(void**)(&api.name)=dlsym(api.library,"curl_" #name);if(!api.name)goto failed;}while(0)
    URL_LOAD(global_init);URL_LOAD(global_cleanup);URL_LOAD(version_info);URL_LOAD(easy_init);URL_LOAD(easy_cleanup);
    URL_LOAD(easy_setopt);URL_LOAD(easy_getinfo);URL_LOAD(multi_init);URL_LOAD(multi_add_handle);
    URL_LOAD(multi_remove_handle);URL_LOAD(multi_perform);URL_LOAD(multi_wait);URL_LOAD(multi_info_read);URL_LOAD(multi_cleanup);
#undef URL_LOAD
    if(api.global_init(CURL_GLOBAL_DEFAULT)!=CURLE_OK)goto failed;
    api.global_initialized=1;
    const curl_version_info_data *version=api.version_info(CURLVERSION_NOW);
    // Synchronous DNS could block outside our poll/cancel budget. Fail closed.
    if(version&&(version->features&CURL_VERSION_ASYNCHDNS))return 0;
failed:
    unload_curl();return -1;
}
struct transfer {
    struct stream *stream;
    int status,headers_done,chunked,has_length,header_error;
    size_t header_bytes;
    unsigned long long length;
};
static size_t headers(char *data,size_t width,size_t count,void *opaque) {
    struct transfer *t=opaque;
    if(width&&count>SIZE_MAX/width)return 0;
    size_t n=width*count;if(n>16384-t->header_bytes)return 0;t->header_bytes+=n;
    if(cancelled||n<2)return 0;
    if(n>=5&&!memcmp(data,"HTTP/",5)) {
        char line[80];size_t take=n<sizeof(line)-1?n:sizeof(line)-1;memcpy(line,data,take);line[take]=0;
        char *space=strchr(line,' ');if(!space||strlen(space)<4||space[1]<'1'||space[1]>'5'||
           !isdigit((unsigned char)space[2])||!isdigit((unsigned char)space[3]))return 0;
        t->status=(space[1]-'0')*100+(space[2]-'0')*10+space[3]-'0';
        t->headers_done=t->chunked=t->has_length=0;t->length=0;return n;
    }
    if(n==2&&!memcmp(data,"\r\n",2)) {
        if(t->status>=100&&t->status<200)return n;
        if(t->status!=200||(!t->has_length&&!t->chunked)||(t->has_length&&t->chunked)||
           (t->has_length&&(!t->length||t->length>MP3_MAX)))return 0;
        t->headers_done=1;return n;
    }
    if(n>15&&!strncasecmp(data,"Content-Length:",15)) {
        size_t at=15;while(at<n&&(data[at]==' '||data[at]=='\t'))at++;
        unsigned long long value=0;size_t digits=0;
        while(at<n&&data[at]>='0'&&data[at]<='9') {
            if(value>MP3_MAX/10u)return 0;
            value=value*10u+(unsigned)(data[at++]-'0');digits++;
        }
        while(at<n&&(data[at]==' '||data[at]=='\t'||data[at]=='\r'||data[at]=='\n'))at++;
        if(!digits||at!=n||value>MP3_MAX||(t->has_length&&t->length!=value))return 0;
        t->has_length=1;t->length=value;
    } else if(n>18&&!strncasecmp(data,"Transfer-Encoding:",18)) {
        size_t at=18;while(at<n&&(data[at]==' '||data[at]=='\t'))at++;
        if(n-at!=9||strncasecmp(data+at,"chunked\r\n",9))return 0;
        t->chunked=1;
    }
    return n;
}
static size_t body(char *data,size_t width,size_t count,void *opaque) {
    struct transfer *t=opaque;
    if(width&&count>SIZE_MAX/width)return 0;
    size_t n=width*count;
    if(n&&!t->stream->first_body_ms)t->stream->first_body_ms=now_ms();
    if(cancelled||!t->headers_done||t->status!=200||ingest(t->stream,(unsigned char*)data,n)) {
        t->stream->error=1;return 0;
    }
    return n;
}
static int fetch(struct stream *s,const unsigned char *url) {
    if(load_curl())return 3;
    CURL *easy=api.easy_init();CURLM *multi=api.multi_init();int added=0,result=3;
    struct transfer t={.stream=s};
    if(!easy||!multi)goto done;
#define SET(option,value) do{if(api.easy_setopt(easy,option,value)!=CURLE_OK)goto done;}while(0)
    SET(CURLOPT_URL,(const char*)url);
    SET(CURLOPT_PROTOCOLS,(long)(CURLPROTO_HTTP|CURLPROTO_HTTPS));
    SET(CURLOPT_FOLLOWLOCATION,0L);SET(CURLOPT_MAXREDIRS,0L);
    SET(CURLOPT_SSL_VERIFYPEER,1L);SET(CURLOPT_SSL_VERIFYHOST,2L);
    SET(CURLOPT_HTTP_VERSION,(long)CURL_HTTP_VERSION_1_1);
    SET(CURLOPT_PROXY,"");SET(CURLOPT_NETRC,(long)CURL_NETRC_IGNORED);
    SET(CURLOPT_HTTPAUTH,0L);SET(CURLOPT_PROXYAUTH,0L);
    SET(CURLOPT_NOSIGNAL,1L);SET(CURLOPT_CONNECTTIMEOUT_MS,3000L);
    SET(CURLOPT_TIMEOUT_MS,(long)NATIVE_URL_TRANSFER_MS);SET(CURLOPT_BUFFERSIZE,(long)WINDOW);
    SET(CURLOPT_HEADERFUNCTION,headers);SET(CURLOPT_HEADERDATA,&t);
    SET(CURLOPT_WRITEFUNCTION,body);SET(CURLOPT_WRITEDATA,&t);
    SET(CURLOPT_TCP_NODELAY,1L);SET(CURLOPT_HTTPGET,1L);
#undef SET
    if(api.multi_add_handle(multi,easy)!=CURLM_OK)goto done;
    added=1;
    while(!cancelled&&now_ms()<s->deadline) {
        int running=0;CURLMcode rc=api.multi_perform(multi,&running);
        if(rc!=CURLM_OK&&rc!=CURLM_CALL_MULTI_PERFORM)goto done;
        if(rc==CURLM_CALL_MULTI_PERFORM)continue;
        if(!running) {
            int remaining=0;CURLMsg *message;CURLcode status=CURLE_FAILED_INIT;int complete=0;
            while((message=api.multi_info_read(multi,&remaining)))
                if(message->msg==CURLMSG_DONE&&message->easy_handle==easy){status=message->data.result;complete=1;}
            long http=0;
            if(complete&&status==CURLE_OK&&!s->error&&api.easy_getinfo(easy,CURLINFO_RESPONSE_CODE,&http)==CURLE_OK&&
               http==200&&t.headers_done&&(!t.has_length||t.chunked||s->total==t.length)&&!decode_available(s,1))result=0;
            goto done;
        }
        int descriptors=0;
        if(api.multi_wait(multi,NULL,0,50,&descriptors)!=CURLM_OK)goto done;
        if(!descriptors)poll(NULL,0,5);
    }
done:
    if(added)api.multi_remove_handle(multi,easy);
    if(easy)api.easy_cleanup(easy);
    if(multi)api.multi_cleanup(multi);
    unload_curl();
    return cancelled?130:result;
}
static int decode_stdin(struct stream *s) {
    unsigned char incoming[4096];
    while(!cancelled&&wait_fd(STDIN_FILENO,POLLIN,s->deadline)) {
        ssize_t n=read(STDIN_FILENO,incoming,sizeof(incoming));
        if(n<0){if(errno==EINTR)continue;return 3;}
        if(!n)return decode_available(s,1)?3:0;
        if(ingest(s,incoming,(size_t)n))return cancelled?130:3;
    }
    return cancelled?130:3;
}
int main(int argc,char **argv) {
    const int offline=argc==2&&!strcmp(argv[1],"--decode-stdin");
    const int runtime_check=argc==2&&!strcmp(argv[1],"--runtime-check");
    if(argc!=1&&!offline&&!runtime_check)return 2;
    struct rlimit no_core={0,0};if(setrlimit(RLIMIT_CORE,&no_core))return 3;
    struct sigaction action={0};action.sa_handler=cancel_signal;sigemptyset(&action.sa_mask);
    sigaction(SIGTERM,&action,NULL);sigaction(SIGINT,&action,NULL);signal(SIGPIPE,SIG_IGN);
    if(runtime_check) {
        if(load_curl())return 3;
        const curl_version_info_data *version=api.version_info(CURLVERSION_NOW);
        printf("{\"type\":\"native_url_audio_runtime\",\"async_dns\":true,\"curl_version_number\":%u}\n",version->version_num);
        unload_curl();return 0;
    }
    struct stream stream={.ready_fd=-1};mp3dec_init(&stream.decoder);
    stream.began_ms=now_ms();
    int flags=fcntl(STDOUT_FILENO,F_GETFL,0);
    if(flags<0||fcntl(STDOUT_FILENO,F_SETFL,flags|O_NONBLOCK)||ready_open(&stream))return 3;
    stream.deadline=now_ms()+NATIVE_URL_TRANSFER_MS;
    int result=3;
    if(offline)result=decode_stdin(&stream);
    else {
        unsigned char url[URL_MAX+2u]={0};size_t size=0;
        if(!read_url(url,&size)&&!cancelled) {
            stream.deadline=now_ms()+NATIVE_URL_TRANSFER_MS;
            result=fetch(&stream,url);
        }
        wipe(url,sizeof(url));
    }
    if(stream.ready_fd>=0)close(stream.ready_fd);
    if(cancelled)result=130;
    fprintf(stderr,"native-url-audio: complete=%s compressed_bytes=%zu pcm_bytes=%zu status=%d\n",
            result==0?"true":"false",stream.total,stream.pcm_bytes,result);
    fprintf(stderr,"{\"type\":\"native_url_audio_timing\",\"begin_mono_ms\":%lld,\"http_first_body_mono_ms\":%lld,\"first_pcm_mono_ms\":%lld,\"finished_mono_ms\":%lld,\"compressed_bytes\":%zu,\"pcm_bytes\":%zu,\"status\":%d}\n",
            (long long)stream.began_ms,(long long)stream.first_body_ms,(long long)stream.first_pcm_ms,
            (long long)now_ms(),stream.total,stream.pcm_bytes,result);
    wipe(&stream,sizeof(stream));
    return result;
}
