/* Edge speech transport. Direct TLS, bounded websocket frames, MP3 stdout. */
#define _GNU_SOURCE
#include "../vendor/curl/curl.h"
#include "protocol.h"
#include <dlfcn.h>
#include <signal.h>
#include <sys/stat.h>
#include <netinet/in.h>
#include <sys/prctl.h>
#include <sys/wait.h>
#include "voices.h"
static CURLcode (*init_curl)(long);
static CURL *(*create_curl)(void);
static CURLcode (*opt)(CURL*,CURLoption,...),(*perform)(CURL*),(*info_curl)(CURL*,CURLINFO,...);
static CURLcode (*send_curl)(CURL*,const void*,size_t,size_t*),(*recv_curl)(CURL*,void*,size_t,size_t*);
static void (*cleanup_curl)(CURL*);
static int load(void){
    void *lib=dlopen("libcurl.so.4",RTLD_LOCAL|RTLD_NOW);
    if(!lib)return -1;
#define LOAD(fn,name) if(!(*(void**)(&fn)=dlsym(lib,"curl_" #name)))return -1
    LOAD(init_curl,global_init);LOAD(create_curl,easy_init);LOAD(opt,easy_setopt);
    LOAD(perform,easy_perform);LOAD(info_curl,easy_getinfo);LOAD(send_curl,easy_send);
    LOAD(recv_curl,easy_recv);LOAD(cleanup_curl,easy_cleanup);
    return init_curl(CURL_GLOBAL_DEFAULT)==CURLE_OK?0:-1;
}
#include <errno.h>
#include <fcntl.h>
#include <poll.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <unistd.h>
#include <time.h>
extern int EVP_EncodeBlock(unsigned char*,const unsigned char*,int);
extern unsigned char *SHA1(const unsigned char*,size_t,unsigned char*);
static CURL *tls;
static int sock,entropy;
static int64_t ms(void){struct timespec ts;clock_gettime(CLOCK_MONOTONIC,&ts);return (int64_t)ts.tv_sec*1000+ts.tv_nsec/1000000;}
static int64_t deadline;
static int io(void *buf,size_t len,int tx){
    unsigned char *p=buf;
    while(len){
        int64_t left=deadline-ms();if(left<=0)return -1;
        size_t n=0;
        CURLcode rc=tx?send_curl(tls,p,len,&n):recv_curl(tls,p,len,&n);
        if(rc==CURLE_AGAIN){
            struct pollfd fd={sock,tx?POLLOUT:POLLIN,0};
            if(poll(&fd,1,(int)left)>0||errno==EINTR)continue;
            return -1;
        }
        if(rc||!n)return -1;
        p+=n;len-=n;
    }
    return 0;
}
static int frame(unsigned op,const unsigned char *p,size_t n){
    unsigned char out[8192];size_t a=0;if(n>sizeof(out)-8)return -1;
    out[a++]=128|op;
    if(n<126)out[a++]=128|n;else{out[a++]=254;out[a++]=n>>8;out[a++]=n;}
    if(read(entropy,out+a,4)!=4)return -1;
    for(size_t i=0;i<n;i++)out[a+4+i]=p[i]^out[a+i%4];
    return io(out,a+4+n,1);
}
static int handshake(const char *path,const char *headers){
    unsigned char rnd[16],key[64],accept[48],digest[20];
    char request[4096],answer[4096];
    if(read(entropy,rnd,sizeof rnd)!=sizeof rnd)return -1;
    EVP_EncodeBlock(key,rnd,sizeof rnd);
    int n=snprintf(request,sizeof request,"GET %s HTTP/1.1\r\nHost: speech.platform.bing.com\r\nUpgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Key: %s\r\n%s\r\n",path,key,headers);
    if(n<1||(size_t)n>=sizeof request||io(request,n,1))return -1;
    strcat((char*)key,"258EAFA5-E914-47DA-95CA-C5AB0DC85B11");
    SHA1(key,strlen((char*)key),digest);EVP_EncodeBlock(accept,digest,20);
    for(size_t i=0;i+1<sizeof answer;i++){
        if(io(answer+i,1,0))return -1;
        if(i>=3&&!memcmp(answer+i-3,"\r\n\r\n",4)){
            answer[i+1]=0;
            if(strncmp(answer,"HTTP/1.1 101 ",13)){
                fprintf(stderr,"Edge TTS: HTTP %.3s\n",i>11?answer+9:"---");return -2;
            }
            char *a=strcasestr(answer,"\r\nSec-WebSocket-Accept:");
            if(!a)return -1;
            a=strchr(a,':')+1;while(*a==' ')a++;
            return !strncmp(a,(char*)accept,28)&&a[28]=='\r'?0:-1;
        }
    }
    return -1;
}
/* Only two constant acknowledgements are reusable. No command, room,
 * conversation text or authorization decision is saved. Keep these small
 * MP3s in private tmpfs, partitioned by voice, with atomic publication. */
#define EDGE_ACK_DIR "/tmp/lx06-edge-ack"
#define ACK_MAX 32768
static char ack_file[96];
static unsigned char spool[192*1024];
static int ack_stat(int fd,struct stat *st){
#ifdef __arm__
    extern int __fxstat(int,int,struct stat *);
    return __fxstat(3,fd,st);
#else
    return fstat(fd,st);
#endif
}
static int ack_open(const char *voice,const char *words){
    int key=!strcmp(words,"好的，控制指令已受理。")?1:!strcmp(words,"好的，指令已受理。")?2:0;
    if(!key)return 0;
    if(mkdir(EDGE_ACK_DIR,0700)&&errno!=EEXIST)return 0;
    int dir=open(EDGE_ACK_DIR,O_RDONLY|O_DIRECTORY|O_NOFOLLOW|O_CLOEXEC);
    if(dir<0)return 0;
    struct stat st;
    int safe=!ack_stat(dir,&st)&&st.st_uid==geteuid()&&!(st.st_mode&077);
    close(dir);
    if(!safe)return 0;
    snprintf(ack_file,sizeof ack_file,EDGE_ACK_DIR "/v1-%s-%d",voice,key);
    int fd=open(ack_file,O_RDONLY|O_CLOEXEC|O_NOFOLLOW|O_NONBLOCK);
    if(fd<0)return 0;
    unsigned char expected[20],actual[20];
    int valid=!ack_stat(fd,&st)&&S_ISREG(st.st_mode)&&st.st_uid==geteuid()&&
              !(st.st_mode&077)&&st.st_size>20&&st.st_size<=ACK_MAX+20;
    size_t bytes=valid?(size_t)st.st_size-20:0;
    valid=valid&&read(fd,expected,20)==20&&read(fd,spool,bytes)==(ssize_t)bytes&&
          SHA1(spool,bytes,actual)&&!memcmp(expected,actual,20);
    close(fd);
    if(!valid)return 0;
    fprintf(stderr,"Edge TTS: receipt cache hit voice=%s\n",voice);
    for(size_t at=0;at<bytes;){
        ssize_t n=write(1,spool+at,bytes-at);
        if(n<0&&errno==EINTR)continue;
        if(n<=0)return -1;
        at+=n;
    }
    return 1;
}
static void ack_save(size_t bytes){
    if(!*ack_file||!bytes||bytes>ACK_MAX)return;
    char tmp[128];
    snprintf(tmp,sizeof tmp,"%s.tmp-%ld",ack_file,(long)getpid());
    int fd=open(tmp,O_WRONLY|O_CREAT|O_EXCL|O_NOFOLLOW|O_CLOEXEC,0600);
    if(fd<0)return;
    unsigned char hash[20];
    int ok=SHA1(spool,bytes,hash)&&write(fd,hash,20)==20&&write(fd,spool,bytes)==(ssize_t)bytes;
    if(close(fd)||!ok||rename(tmp,ack_file))unlink(tmp);
}

/* The embedded curl predates per-address retry policies. If the first
 * handshake failed, prefer another DNS answer on retry 1. Retry 2 again
 * allows the complete answer set (including single-address networks). */
static struct in_addr last_v4,skip_v4;
static curl_socket_t edge_socket(void *unused,curlsocktype purpose,struct curl_sockaddr *addr){
    (void)unused;(void)purpose;
    if(addr->family==AF_INET&&addr->addrlen>=sizeof(struct sockaddr_in)){
        struct sockaddr_in a;
        memcpy(&a,&addr->addr,sizeof a);
        if(skip_v4.s_addr&&a.sin_addr.s_addr==skip_v4.s_addr)return CURL_SOCKET_BAD;
        last_v4=a.sin_addr;
    }
    return socket(addr->family,addr->socktype|SOCK_CLOEXEC,addr->protocol);
}
static int emitted;
static int receive(int64_t start){
    static unsigned char data[65537];
    /* A prefetched sentence can wait for the previous sentence to finish.
     * Do not let the decoder's PCM pipe stall websocket receipt. At 48 kbps
     * this bounded spool covers the decoder's entire 30 s input limit. */

    size_t used=0,total=0,sent=0;
    int flags=fcntl(1,F_GETFL);
    if(flags<0||fcntl(1,F_SETFL,flags|O_NONBLOCK)<0)return 1;
    int kind=0;
    for(;;){
        unsigned char h[8];
        if(io(h,2,0)||(h[0]&112)||(h[1]&128))return 1;
        int op=h[0]&15,fin=h[0]&128;size_t n=h[1]&127;
        if(n==126){if(io(h,2,0))return 1;n=(h[0]<<8)|h[1];}else if(n==127)return 1;
        if(op>=8){
            unsigned char payload[125];
            if(n>125||!fin||op==8||io(payload,n,0))return 1;
            if(op==9&&frame(10,payload,n))return 1;
            continue;
        }
        if(op){if(kind||op>2)return 1;kind=op;}
        if(!kind||n>sizeof(data)-1-used||io(data+used,n,0))return 1;
        used+=n;if(!fin)continue;
        data[used]=0;
        if(kind==1&&strstr((char*)data,"Path:turn.end")){
            fprintf(stderr,"Edge TTS: end=%ldms mp3=%zu\n",(long)(ms()-start),total);
            if(!total)return 1;
            ack_save(total);
            /* The network transaction is over. Backpressure here is normal.
             * The player still owns cancellation and the decoder deadline. */
            alarm(65);
            if(fcntl(1,F_SETFL,flags & ~O_NONBLOCK)<0)return 1;
            while(sent<total){
                ssize_t w=write(1,spool+sent,total-sent);
                if(w<0&&errno==EINTR)continue;
                if(w<=0)return 1;
                sent+=(size_t)w;
            }
            return 0;
        }
        if(kind==2){
            if(used<2)return 1;
            size_t hdr=((size_t)data[0]<<8)|data[1],at=hdr+2;
            if(at>used||!memmem(data+2,hdr,"Path:audio",10))return 1;
            if(used>at){
                if(!memmem(data+2,hdr,"audio/mpeg",10))return 1;
                emitted=1;
                if(!total)fprintf(stderr,"Edge TTS: first=%ldms\n",(long)(ms()-start));
                if(used-at>sizeof spool-total)return 1;
                memcpy(spool+total,data+at,used-at);total+=used-at;
                while(sent<total){
                    ssize_t w=write(1,spool+sent,total-sent);
                    if(w<0&&errno==EINTR)continue;
                    if(w<0&&(errno==EAGAIN||errno==EWOULDBLOCK))break;
                    if(w<=0)return 1;
                    sent+=(size_t)w;
                }
                deadline=ms()+7000;
            }
        }
        used=0;kind=0;
    }
}

static int request(const char *voice,const char *words){
    int64_t start=ms();deadline=start+7000;
    time_t now=time(NULL);struct tm tm;
    char stamp[96],path[640],headers[1200],config[512],ssml[4096],ids[3][33],tag[82];
    if(!gmtime_r(&now,&tm)||!strftime(stamp,sizeof stamp,"%a %b %d %Y %H:%M:%S GMT+0000 (Coordinated Universal Time)",&tm))return 2;
    if(edge_header(tag,now))return 2;
    for(unsigned i=0;i<3;i++){unsigned char r[16];if(read(entropy,r,16)!=16)return 2;puthex(ids[i],r,16);}
    snprintf(path,sizeof path,"%s&ConnectionId=%s&Sec-MS-GEC=%s&Sec-MS-GEC-Version=%s",ed_base,ids[0],tag,ed_version);
    snprintf(headers,sizeof headers,"%sCookie: muid=%s;\r\n",ed_headers,ids[1]);
    snprintf(config,sizeof config,"X-Timestamp:%s\r\nContent-Type:application/json; charset=utf-8\r\nPath:speech.config\r\n\r\n"
        "{\"context\":{\"synthesis\":{\"audio\":{\"metadataoptions\":{\"sentenceBoundaryEnabled\":\"true\",\"wordBoundaryEnabled\":\"false\"},\"outputFormat\":\"audio-24khz-48kbitrate-mono-mp3\"}}}}\r\n",stamp);
    int len=snprintf(ssml,sizeof ssml,"X-RequestId:%s\r\nContent-Type:application/ssml+xml\r\nX-Timestamp:%sZ\r\nPath:ssml\r\n\r\n"
        "<speak version='1.0' xmlns='http://www.w3.org/2001/10/synthesis' xml:lang='en-US'>"
        "<voice name='Microsoft Server Speech Text to Speech Voice (zh-CN, %sNeural)'>"
        "<prosody pitch='+0Hz' rate='+0%%' volume='+0%%'>%s</prosody></voice></speak>",ids[2],stamp,voice,words);
    if(len<1||len>=(int)sizeof ssml)return 2;
    if(!(tls=create_curl()))return 2;
#define SET(k,v) if(opt(tls,k,v))return 3
    SET(CURLOPT_OPENSOCKETFUNCTION,edge_socket);
    SET(CURLOPT_URL,"https://speech.platform.bing.com/");
    SET(CURLOPT_CONNECT_ONLY,1L);SET(CURLOPT_PROXY,"");SET(CURLOPT_NOSIGNAL,1L);
    SET(CURLOPT_SSL_VERIFYPEER,1L);SET(CURLOPT_SSL_VERIFYHOST,2L);
    SET(CURLOPT_CAINFO,"/etc/ssl/certs/ca-certificates.crt");
    SET(CURLOPT_CONNECTTIMEOUT_MS,4500L);SET(CURLOPT_HTTP_VERSION,CURL_HTTP_VERSION_1_1);
    CURLcode rc=perform(tls);
    if(rc||info_curl(tls,CURLINFO_ACTIVESOCKET,&sock)||sock<0){
        fprintf(stderr,"Edge TTS: connection error %d elapsed_ms=%ld\n",rc,(long)(ms()-start));
        return rc==CURLE_PEER_FAILED_VERIFICATION||rc==CURLE_SSL_CACERT||rc==CURLE_SSL_CACERT_BADFILE?2:3;
    }
    int hs=handshake(path,headers);
    if(hs)return hs==-2?4:3;
    if(frame(1,(unsigned char*)config,strlen(config))||frame(1,(unsigned char*)ssml,len))return 5;
    return receive(start)?6:0;
}
static int run_edge(const char *voice){
    char words[3073];size_t used=0;
    for(int i=0;;i++){
        int c=getchar();if(c==EOF)break;
        if(i>=512||c==0)return 2;
        const char *entity=c=='<'?"&lt;":c=='>'?"&gt;":c=='&'?"&amp;":NULL;
        if(entity){size_t n=strlen(entity);memcpy(words+used,entity,n);used+=n;}
        else words[used++]=(c<32?' ':c);
    }
    if(!used||ferror(stdin))return 2;
    words[used]=0;
    int cached=ack_open(voice,words);
    if(cached)return cached>0?0:1;
    entropy=open("/dev/urandom",O_RDONLY|O_CLOEXEC);
    if(entropy<0||load())return 2;
    int status=2;
    for(int attempt=0;attempt<3;attempt++){
        if(attempt)usleep(250000u*attempt);
        skip_v4.s_addr=attempt==1&&status==3?last_v4.s_addr:0;
        alarm(12);status=request(voice,words);
        if(tls){cleanup_curl(tls);tls=NULL;}
        if(status)fprintf(stderr,"Edge TTS: attempt=%d stage=%d audio_started=%d\n",attempt+1,status,emitted);
        if(!status||emitted||status==4||status==2)break;
        /* No retry after audio starts, upgrade refusal or certificate errors. */
    }
    return status;
}
/* Leave the player's stdin and stdout under the same session process group.
 * Death of the decoder also terminates its network worker. */
int edge_audio(const char *name,int (*decode)(int,int)){
    const char *voice=edge_voice(name);
    if(!voice||!*voice)return 2;
    int fd[2];if(pipe2(fd,O_CLOEXEC))return 2;
    pid_t parent=getpid(),pid=fork();
    if(!pid){
        signal(SIGTERM,SIG_DFL);signal(SIGINT,SIG_DFL);signal(SIGPIPE,SIG_DFL);
        if(prctl(PR_SET_PDEATHSIG,SIGKILL)||getppid()!=parent||dup2(fd[1],1)<0)_exit(2);
        close(fd[0]);close(fd[1]);_exit(run_edge(voice));
    }
    close(fd[1]);if(pid<0){close(fd[0]);return 2;}
    int rc=decode(fd[0],0),status=0;
    close(fd[0]);if(rc)kill(pid,SIGKILL);
    while(waitpid(pid,&status,0)<0)if(errno!=EINTR)return 2;
    return rc?rc:WIFEXITED(status)?WEXITSTATUS(status):2;
}
