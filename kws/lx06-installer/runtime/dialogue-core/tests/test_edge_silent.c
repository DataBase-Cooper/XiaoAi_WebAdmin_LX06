/* No hardware or network. Run with test_edge_silent.py. */
#define main dc_unused_program_main
#include "../main.c"
#undef main
#include "../tts.c"
#include <assert.h>
static void ignore_tag(void *unused,dc_tag tag){}
static void ignore_close(void *unused){}
static void ignore_light(void *unused,dc_tag tag,uint64_t seq,enum dc_state state){}
static int no_replay(void *unused,dc_tag tag,const char *question){abort();}
int main(int argc,char **argv){
    assert(argc==3);
    struct core c={0};dc_config config={0};
    dc_session_ops ops={NULL,ignore_tag,ignore_tag,no_replay,ignore_close,ignore_light};
    assert(!dc_session_open(&c.session,11,&config,&ops,"",now_ms()));
    assert(!dc_session_ready(&c.session,now_ms()));
    c.account=dc_account_create();assert(c.account);
    c.voice_id="Xiaoyi";
    dc_tts_config cfg={"/unused",argv[2],0};
    c.tts=dc_tts_create(&cfg);assert(c.tts);
    strcpy(c.tts->edge,"晓伊");c.tts_ready=1;
    for(int turn=1;turn<=2;turn++){
        c.synthesis_sequence=0;c.end_after_reply=turn==2;
        dc_tag tag=dc_session_reply(&c.session,turn,now_ms());
        assert(tag.reply_generation==(unsigned)turn);
        assert(!dc_account_start(c.account,tag,"测试",argv[1],"model",now_ms()));
        uint64_t end=now_ms()+3000;
        while(c.session.control.reply_live&&!c.failed&&now_ms()<end){
            text_audio(&c,now_ms());dc_tts_tick(c.tts,now_ms());usleep(2000);
        }
        assert(!c.failed&&!c.session.control.reply_live&&!dc_tts_slots(c.tts));
        assert(dc_account_drained(c.account));
        assert(c.session.control.state==(turn==1?DC_LISTENING:DC_CLOSING));
    }
    dc_tts_shutdown(c.tts,now_ms());
    for(int n=0;n<500&&!dc_tts_quiescent(c.tts);n++){dc_tts_tick(c.tts,now_ms());usleep(2000);}
    assert(!dc_tts_destroy(c.tts));assert(!dc_account_destroy(c.account));
    puts("silent Edge recovery passed");
}
