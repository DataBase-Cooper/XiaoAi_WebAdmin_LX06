#define _GNU_SOURCE
#define main original_detector
#include "../hooks/wakeword/wakeword_template.c"
#undef main
#include <assert.h>

static int16_t fixture_speech(unsigned sample,uint32_t random) {
    double t=sample/16000.;
    if(t<0.08 || t>=.93) return 0;
    double env=.10+.90*pow(sin(4.0*3.141592653589793*t),2);
    double phase=6.283185307179586*(140*t+36*t*t+2*sin(8*t));
    return (int16_t)(env*(4500*sin(phase)+3100*sin(2*phase)+(int)(random>>23)-256));
}

static void retry_tail(const char *mode,unsigned char *frame,int cloud) {
    int16_t pcm[92][320];uint32_t seed=731283;
    Model model={0};strcpy(model.label,"alpha");
    int width=16000,end=1800,cooldown=0,used=28800;
    for(int k=0;k<92;k++) for(int j=0;j<320;j++) {
        seed=1664525*seed+1013904223;
        pcm[k][j]=k<40 || k>=90 ? 0 : fixture_speech((k-40)*320+j,seed);
    }
    uint64_t now=pair_now_ms();
    for(int k=0;k<92;k++) {
        uint64_t pos=(uint64_t)k*320;
        uint64_t stamp=cloud && k==91 ? pair_now_ms() : now-(90-k>0 ? 90-k : 0)*20;
        memcpy(frame+36,&pos,8);memcpy(frame+44,&stamp,8);memcpy(frame+52,pcm[k],640);
        if(k==89) {
            paired->stock_next=pos+320;paired->stock_stamp[k*2]=paired->stock_stamp[k*2+1]=stamp;
            p05_ring_push(pcm[k]);
            float score=.18f,rms=2000,gate=.24f,trails[1][3]={{.18f,.18f,.18f}};
            p05_decide(&model,1,&score,&rms,&width,trails,&end,&gate,used,90,&cooldown,&used);
            assert((cloud ? p05_cloud_tail.through!=0 : pair_retry.samples==width) && !published_receipt_id);
            if(!strcmp(mode,"tail-source")) frame[4]++;
            if(!strcmp(mode,"tail-idle")) frame[20]++;
            if(!strcmp(mode,"tail-expired")) pair_retry.expires=p05_cloud_tail.expires=0;
            if(!strcmp(mode,"tail-gap")) continue;
        }
        pair_observe(frame);
        if(cloud && k>=89) (void)p05_wait_cloud_tail(&model,1,k+1,&cooldown,&used);
        if(k<89) {
            paired->have_stock=1;memset(paired->stock,9,16);paired->stock_next=pos+320;
            paired->stock_stamp[k*2]=paired->stock_stamp[k*2+1]=stamp;
            p05_ring_push(pcm[k]);
        }
    }
    assert(!pair_retry.samples && !p05_cloud_tail.through);
    p05_flush_event();
}
int main(int argc,char **argv) {
    if(argc!=2 && argc!=4) return 2;
    const char *mode=argv[1];
    paired=calloc(1,sizeof(*paired));assert(paired);
    unsigned char idle[16],frame[LX06_WAKE_FRAME_BYTES]={0};
    memset(idle,17,16);memcpy(frame,"KWE2",4);
    memset(frame+4,33,16);memcpy(frame+20,idle,16);
    int fd=open(LX06_IDLE_EPOCH_FILE,O_WRONLY|O_CREAT|O_TRUNC,0600);
    assert(fd>=0 && write(fd,idle,16)==16);close(fd);
    if(!strncmp(mode,"tail-",5)) { retry_tail(mode,frame,0);return 0; }
    if(!strncmp(mode,"cloud-tail-",11)) { retry_tail(mode+6,frame,1);return 0; }
    uint64_t now=pair_now_ms();
    uint32_t random=723057u,other=5479u;
    FILE *expected=fopen("expected.pcm","wb");assert(expected);
    int samples=16000,end_ms=1800;
    unsigned blocks=120;
    int16_t *actual_stock=NULL,*actual_physical=NULL;
    if(argc==4) {
        FILE *a=fopen(argv[2],"rb"),*b=fopen(argv[3],"rb");assert(a && b);
        assert(!fseek(a,0,SEEK_END));
        long bytes=ftell(a);assert(bytes>0 && bytes<=2*MAX_UTT_SAMPLES && !(bytes%640));
        rewind(a);samples=bytes/2;
        actual_stock=malloc(bytes);actual_physical=malloc(bytes);
        assert(actual_stock && actual_physical);
        assert(fread(actual_stock,1,bytes,a)==(size_t)bytes && fread(actual_physical,1,bytes,b)==(size_t)bytes && fgetc(b)==EOF);
        fclose(a);fclose(b);
        int offset=0,n=wake_cloud_scored_clip(actual_physical,samples,&offset);
        assert(n>0 && n<=WAKE_CLOUD_MAX_SAMPLES && offset>=0 && offset+n<=samples);
        assert(fwrite(actual_physical+offset,2,n,expected)==(size_t)n);
        end_ms=400+samples/16;
        blocks=end_ms/20+3;
    }
    for(unsigned k=0;k<blocks;k++) {
        int16_t stock[320],physical[320];
        for(unsigned j=0;j<320;j++) {
            random=random*1664525u+1013904223u;
            other=other*1664525u+1013904223u;
            stock[j]=(int16_t)((int)(random>>18)-8192);
            if(!strncmp(mode,"near-",5) && strncmp(mode,"near-noise",10))
                stock[j]=k<40 || k>=90 ? 0 : fixture_speech((k-40)*320+j,random);
            if(!strcmp(mode,"near-off-distinct") && k<32)
                stock[j]=fixture_speech(k*320+j,random);
            if(!strcmp(mode,"near-off-quiet")) stock[j]/=32;
            physical[j]=(!strcmp(mode,"no-proof") || !strcmp(mode,"near-off-other")) ? (int16_t)((int)(other>>18)-8192) : stock[j]/2;
        }
        if(actual_stock) {
            memset(stock,0,sizeof(stock));memset(physical,0,sizeof(physical));
            if(k>=20 && k<20+(unsigned)samples/320) {
                memcpy(stock,actual_stock+(k-20)*320,sizeof(stock));
                memcpy(physical,actual_physical+(k-20)*320,sizeof(physical));
            }
        } else if(k>=40 && k<90) assert(fwrite(physical,2,320,expected)==320);
        uint64_t pos=(uint64_t)k*320,stamp=now-(blocks-1-k)*20;
        memcpy(frame+36,&pos,8);memcpy(frame+44,&stamp,8);memcpy(frame+52,physical,sizeof(physical));
        pair_observe(frame);
        paired->have_stock=1;memset(paired->stock,9,16);paired->stock_next=pos+320;
        paired->stock_stamp[2*k]=paired->stock_stamp[2*k+1]=stamp;
        p05_ring_push(stock);
    }
    fclose(expected);
    if(!strncmp(mode,"near-",5)) {
        Model models[2]={0};
        strcpy(models[0].label,"alpha");strcpy(models[1].label,"beta");
        float scores[2]={.23f,.35f},gates[2]={.21f,.21f},rms[2]={2000,2000};
        if(!strncmp(mode,"near-strong-",12)) scores[0]=.16f;
        if(!strcmp(mode,"near-match")) { scores[0]=.28f;gates[0]=.25f; }
        if(!strcmp(mode,"near-cloud-close")) scores[1]=.24f;
        if(!strcmp(mode,"near-cloud-quiet")) rms[0]=rms[1]=250;
        if(!strcmp(mode,"near-ceiling")) { scores[0]=.296f;gates[0]=.26f; }
        if(!strcmp(mode,"near-band")) gates[0]=.19f;
        if(!strcmp(mode,"near-off-limit")) { scores[0]=.266f;gates[0]=.24f; }
        if(!strncmp(mode,"near-off-rival",14)) { scores[0]=.260555f;gates[0]=.229521f;scores[1]=.293525f; }
        if(!strcmp(mode,"near-off-rival-close")) scores[1]=.284f;
        if(!strcmp(mode,"near-off-rival-lowest")) { scores[1]=.2601f;gates[1]=.245f; }
        if(!strcmp(mode,"near-off-band")) gates[0]=.18f;
        if(!strncmp(mode,"near-off-rival-wide",19) || !strcmp(mode,"near-cloud-wide")) {
            scores[0]=.254686f;gates[0]=.211471f;scores[1]=.296261f;gates[1]=.229521f;
        }
        if(!strcmp(mode,"near-off-rival-wide-limit")) { scores[0]=.2611f;gates[0]=.22f; }
        if(!strcmp(mode,"near-off-rival-wide-margin")) scores[1]=.293f;
        if(!strcmp(mode,"near-off-close")) { scores[1]=.228f;gates[1]=.21f; }
        if(!strcmp(mode,"near-off-distinct") || !strcmp(mode,"near-off-noise-winner")) {
            scores[0]=.18f; scores[1]=.17f;
        }
        if(!strcmp(mode,"near-noise-pass")) scores[0]=.18f;
        if(!strcmp(mode,"near-off-video")) {
            /* Screen recording: cloud off, one word narrowly passed while
             * the other was in the comparison band, gap about 0.072. */
            scores[0]=.26f*.998119f;gates[0]=.26f;
            scores[1]=.270747f;gates[1]=.25302f;
        }
        int busy=!strcmp(mode,"near-off-busy") ? lx06_session_take_idle() : -1;
        int windows[2]={samples,samples}, ends[2]={end_ms,end_ms},cooldown=0,used=samples;
        if(!strcmp(mode,"near-off-noise-winner")) { windows[1]=9600; ends[1]=800; }
        if(!strcmp(mode,"near-off-distinct")) { windows[1]=9600; ends[1]=640; }
        if(!strcmp(mode,"near-off-rival-missing")) windows[1]=0;
        float trails[2][3]={{scores[0],scores[0],scores[0]},{.35f,.35f,.35f}};
        if(!strncmp(mode,"near-off-rival",14)) {
            for(int j=0;j<2;j++) if(windows[j]) {
                for(int z=0;z<3;z++) trails[j][z]=scores[j];
                p05_observe_score(2,end_ms,j,0,samples,scores[j],rms[j],trails[j]);
            }
            if(!strcmp(mode,"near-off-rival-prior") || !strcmp(mode,"near-off-rival-same")) {
                /* The former opponent is below the required raw margin.
                 * Disjoint speech must not interfere; a shifted window from
                 * this utterance must still be considered. */
                scores[1]=.244562f;
                int prior=!strcmp(mode,"near-off-rival-prior");
                ends[1]=end_ms-(prior ? 1000 : 160);
                float contender[3]={scores[1],scores[1],scores[1]};
                p05_observe_score(1,ends[1],1,0,prior ? 9600 : samples,scores[1],rms[1],contender);
            }
        }
        if(!strcmp(mode,"near-off-distinct")) {
            assert(p05_window_has_speech(windows[1],ends[1]));
            assert(!p05_same_audio(windows[0],ends[0],windows[1],ends[1]));
            /* The earlier valid word is the runner-up by acoustic score. */
            scores[1]=.19f;
        }
        p05_decide(models,2,scores,rms,windows,trails,ends,gates,used,blocks,&cooldown,&used);
        if(busy>=0) close(busy);
        uint64_t pos=blocks*320,stamp=pair_now_ms();
        memcpy(frame+36,&pos,8);memcpy(frame+44,&stamp,8);
        if(!strcmp(mode,"near-source")) frame[4]++;
        pair_observe(frame);
        p05_flush_event();
        return 0;
    }
    int owner=!strcmp(mode,"active") ? lx06_session_take_idle() : -1;
    int observer=!strcmp(mode,"capture") ? lx06_idle_epoch_observe(idle) : -1;
    if(!strcmp(mode,"capture")) {
        assert(observer>=0 && setenv("LX06_WAKE_SESSION",LX06_SESSION_FILE,1)==0);
        assert(lx06_idle_epoch_take(idle)<0);
    }
    char response[80]={0};int elapsed=0;
    int rc=p05_verify_scored_window(samples,end_ms,response,sizeof(response),&elapsed);
    if(owner>=0) close(owner);
    if(!strcmp(mode,"no-proof") || !strcmp(mode,"active")) return rc==P05_CLOUD_UNPAIRED ? 0 : 3;
    if(!strcmp(mode,"cloud-change")) return rc==-3 ? 0 : 4;
    assert(rc==1 && !strcmp(response,"ok"));
    assert(p05_emit_paired("小智小智",.1f,samples,end_ms,0,0,NULL));
    assert(!p05_emit_paired("小智小智",.1f,samples,end_ms,0,0,NULL));
    if(!strcmp(mode,"post-source")) frame[4]++;
    uint64_t pos=blocks*320,stamp=pair_now_ms();
    memcpy(frame+36,&pos,8);memcpy(frame+44,&stamp,8);
    pair_observe(frame);
    pos+=320;memcpy(frame+36,&pos,8);pair_observe(frame);
    if(observer>=0) close(observer);
    return 0;
}
