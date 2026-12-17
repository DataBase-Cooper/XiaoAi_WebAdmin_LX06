/* LX06_TEST_FIXTURE_ONLY: real store/log/driver/K6 with original wire loan.
 * Original owner provenance/lease are injected, not production acceptance. */
#define main owner_store_log_main
#include "flow_session_log_fixture.c"
#undef main
#include <sys/stat.h>
#include "../../../../runtime/dialogue-core/bridge/flow_owner_store.h"
static br_store owner_disk,other_disk,box_disk;
static br_flow_owner_store owner;
static br_inbox box,box_before;
static br_result identity,result;
static const br_result *identity_rows[16];
static br_flow_session_log_binding binding;
static br_flow_session_log_step owner_steps[16];
static unsigned char expected[7388],old[7388],disk_bytes[7388];
static size_t expected_size,old_size;
static int new_proof=1,old_proof=1,k6_proof=1,new_calls,old_calls,k6_calls,reenter;
static unsigned char *loan(void){return t.core.core.core.wire;}
static void clean(void){
    for(unsigned i=0;i<BR_FLOW_OWNER_HANDOFF_BYTES;i++)assert(!loan()[i]);
    assert(!owner.busy);erased();
}
static int store_query(const br_result **out){
    return br_flow_owner_store_result(&owner,&loaded,0,&box,&identity,out);
}
static int save(void);
static void store_recurse(void){
    if(!reenter)return;
    const br_result *out=(void *)1;
    assert(store_query(&out)==BR_INVALID&&!out);
    assert(save()==BR_INVALID);
}
static int current(void *p,const void *bytes,size_t n){
    assert(p==&owner&&owner.busy);new_calls++;store_recurse();
    return n==expected_size&&!memcmp(bytes,expected,n)?new_proof:0;
}
static int previous(void *p,const void *bytes,size_t n){
    assert(p==&owner&&owner.busy);old_calls++;store_recurse();
    return n==old_size&&((!n&&!bytes)||(n&&bytes&&!memcmp(bytes,old,n)))?old_proof:0;
}
static int association(void *p,const br_result *r){(void)p;(void)r;k6_calls++;store_recurse();return k6_proof;}
static int save(void){
    return br_flow_owner_store_save(&owner,&binding,owner_steps,identity_rows,1,previous,&owner);
}
static void encode(unsigned count){
    assert(br_flow_owner_handoff_encode(&binding,owner_steps,identity_rows,count,
        expected,sizeof expected,&expected_size)==1);
}
static void remember(void){memcpy(old,expected,sizeof old);old_size=expected_size;}
static void disk_equals(const unsigned char *bytes,size_t n){
    size_t length=0;assert(br_store_read(&owner_disk,disk_bytes,sizeof disk_bytes,&length)==1);
    assert(length==n&&!memcmp(bytes,disk_bytes,n));
}
static void check(int wanted){
    const br_result *out=(void *)1;box_before=box;
    int sends=t.core.core.core.sends,closes=t.core.core.core.transport.closes;
    fail_sync=1;assert(store_query(&out)==wanted);assert(fail_sync==1);fail_sync=0;
    if(wanted==1)assert(out==&box.rows[0].result&&!strcmp(out->text,result.text));else assert(!out);
    assert(!memcmp(&box,&box_before,sizeof box));
    assert(t.core.core.core.sends==sends&&t.core.core.core.transport.closes==closes);clean();
}
static void reopen_owner(void){
    br_store_close(&owner_disk);assert(!br_store_open_owner(&owner_disk,t.dir));
    assert(br_flow_owner_store_init(&owner,&owner_disk,loan(),BR_FLOW_OWNER_HANDOFF_BYTES,current,&owner)==1);
}
static void write_raw(const void *bytes,size_t n){assert(!br_store_write(&owner_disk,bytes,n));}
static void raw_file(const char *name,unsigned char *bytes,size_t *n){
    int fd=openat(t.dir,name,O_RDONLY|O_NOFOLLOW|O_CLOEXEC);assert(fd>=0);
    ssize_t got=read(fd,bytes,7500);assert(got>=0);*n=(size_t)got;assert(!close(fd));
}
static void replace_file(const unsigned char *bytes,size_t n){
    int fd=openat(t.dir,"flow-owner.v1",O_WRONLY|O_TRUNC|O_NOFOLLOW|O_CLOEXEC);assert(fd>=0);
    assert(write(fd,bytes,n)==(ssize_t)n&&!close(fd));
}
#ifndef BR_OWNER_STORE_MAIN
#define BR_OWNER_STORE_MAIN main
#endif
int BR_OWNER_STORE_MAIN(int argc,char **argv){
    assert(argc==4);FILE *f=fopen(argv[3],"rb");assert(f);caps_size=fread(caps_bytes,1,sizeof caps_bytes,f);fclose(f);
    unsigned mode=(unsigned)strtoul(argv[2],NULL,10);
    for(unsigned i=0;i<16;i++)snprintf(cmds[i],37,"01939000-0000-7000-8000-%012u",i+1);
    prime(argv[1],1);assert(dispatch(0)==BR_FLOW_WAIT);assert(load()==1);
    binding=original();memcpy(owner_steps,loaded.steps,sizeof owner_steps);
    identity.epoch=7;strcpy(identity.command_id,cmds[0]);strcpy(identity.task_id,"original-task");
    strcpy(identity.app_version,"original-app");strcpy(identity.hook_version,"original-hook");identity_rows[0]=&identity;
    result=identity;strcpy(result.text,"original result");encode(1);
    assert(!br_store_open_owner(&owner_disk,t.dir));
    assert(br_flow_owner_store_init(&owner,&owner_disk,loan(),BR_FLOW_OWNER_HANDOFF_BYTES,current,&owner)==1);
    assert(!br_store_open(&box_disk,t.dir));assert(!br_inbox_open(&box,&box_disk,association,NULL));
    assert(br_inbox_receive(&box,&result,0,99,100000,1,1,60)==BR_ACCEPTED);k6_calls=0;
    if(mode==0){check(BR_INVALID);assert(!new_calls&&!old_calls&&!k6_calls);}
    else if(mode>=1&&mode<=3){
        old_proof=mode==1?0:mode==2?2:-1;assert(save()==BR_INVALID);clean();
        size_t n=99;assert(!br_store_read(&owner_disk,disk_bytes,sizeof disk_bytes,&n)&&!n);assert(!new_calls);
    }else if(mode>=4&&mode<=6){
        new_proof=mode==4?0:mode==5?2:-1;assert(save()==BR_INVALID);clean();
        size_t n=99;assert(!br_store_read(&owner_disk,disk_bytes,sizeof disk_bytes,&n)&&!n);
    }else if(mode==7){
        assert(br_flow_owner_store_save(&owner,&binding,owner_steps,identity_rows,1,NULL,NULL)==BR_INVALID);clean();
    }else if(mode==8||mode==9){
        fail_sync=mode==8?1:2;assert(save()==BR_IO);clean();assert(owner.blocked);
        assert(owner_disk.poisoned==(mode==9));assert(save()==BR_IO);check(BR_IO);
        fail_sync=0;reopen_owner();
        if(mode==8){check(BR_INVALID);assert(save()==1);}
        else disk_equals(expected,expected_size);
        check(1);
    }else if(mode==10){
        br_store wrong;assert(!br_store_open_schedule(&wrong,t.dir));
        assert(br_flow_owner_store_init(&owner,&wrong,loan(),7388,current,&owner)==BR_INVALID);br_store_close(&wrong);
        assert(br_flow_owner_store_init(NULL,&owner_disk,loan(),7388,current,&owner)==BR_INVALID);
        assert(br_flow_owner_store_init(&owner,NULL,loan(),7388,current,&owner)==BR_INVALID);
        assert(br_flow_owner_store_init(&owner,&owner_disk,NULL,7388,current,&owner)==BR_INVALID);
        assert(br_flow_owner_store_init(&owner,&owner_disk,loan(),7387,current,&owner)==BR_INVALID);
        assert(br_flow_owner_store_init(&owner,&owner_disk,loan(),7388,NULL,&owner)==BR_INVALID);
        const br_result *out=(void *)1;
        assert(br_flow_owner_store_result(NULL,&loaded,0,&box,&identity,&out)==BR_INVALID&&!out);
        assert(br_flow_owner_store_result(&owner,&loaded,0,&box,&identity,NULL)==BR_INVALID);
        assert(br_flow_owner_store_save(NULL,&binding,owner_steps,identity_rows,1,previous,&owner)==BR_INVALID);
    }else if(mode==11){
        identity_rows[0]=NULL;encode(1);assert(save()==1);clean();check(BR_INVALID);assert(!k6_calls);
        remember();identity_rows[0]=&identity;encode(1);assert(save()==1);clean();check(1);disk_equals(expected,expected_size);
    }else if(mode==12){
        assert(br_store_open_owner(&other_disk,t.dir)==-1);
        assert(!br_store_open_schedule(&other_disk,t.dir));assert(!br_store_write(&other_disk,"unrelated",9));
        assert(save()==1);size_t n=0;assert(br_store_read(&other_disk,disk_bytes,sizeof disk_bytes,&n)==1&&n==9&&!memcmp(disk_bytes,"unrelated",9));
        br_store_close(&other_disk);check(1);
    }else if(mode==13){
        encode(0);
        assert(br_flow_owner_store_save(&owner,&binding,owner_steps,identity_rows,0,previous,&owner)==1);clean();check(BR_INVALID);
        assert(br_flow_owner_handoff_validate(NULL,0)==BR_INVALID);
    }else if(mode==14){
        binding.count=16;for(unsigned i=0;i<16;i++){
            owner_steps[i].ticket=i+1;strcpy(owner_steps[i].command,cmds[i]);identity_rows[i]=&identity;
        }
        /* Each row needs its own exact command; reuse one by supplying unknown
         * associations for rows1..15, then exercise full known rows below. */
        static br_result rows[16];
        for(unsigned i=0;i<16;i++){rows[i]=identity;strcpy(rows[i].command_id,cmds[i]);identity_rows[i]=rows+i;}
        encode(16);assert(expected_size==7388);
        assert(br_flow_owner_store_save(&owner,&binding,owner_steps,identity_rows,16,previous,&owner)==1);clean();
        disk_equals(expected,expected_size);assert(br_flow_owner_handoff_validate(disk_bytes,expected_size)==1);
    }else{
        assert(save()==1);clean();remember();
        if(mode==15){reopen_owner();br_store_close(&box_disk);assert(!br_store_open(&box_disk,t.dir));assert(!br_inbox_open(&box,&box_disk,association,NULL));check(1);check(1);}
        else if(mode==16){reenter=1;check(1);assert(save()==1);clean();disk_equals(expected,expected_size);}
        else if(mode>=17&&mode<=19){new_proof=mode==17?0:mode==18?2:-1;check(BR_INVALID);assert(!k6_calls);}
        else if(mode>=20&&mode<=22){old_proof=mode==20?0:mode==21?2:-1;assert(save()==BR_INVALID);clean();disk_equals(old,old_size);}
        else if(mode==23){k6_proof=0;check(BR_INVALID);}
        else if(mode==24){strcpy(box.rows[0].result.hook_version,"different");check(BR_INVALID);}
        else if(mode==25){box.count=0;check(0);}
        else if(mode==26){assert(!unlinkat(t.dir,"flow-journal.v1",0));check(BR_IO);assert(loaded.blocked&&!owner.blocked);}
        else if(mode==27){assert(!unlinkat(t.dir,"flow-owner.v1",0));check(BR_INVALID);assert(!owner.blocked);old_proof=0;assert(save()==BR_INVALID);clean();}
        else if(mode==28){
            for(size_t n=0;n<expected_size;n++){
                write_raw(expected,n);reopen_owner();check(BR_IO);assert(owner.blocked);assert(save()==BR_IO);
            }
            write_raw(expected,expected_size);reopen_owner();check(1);
        }else if(mode==29){
            for(size_t i=0;i<expected_size;i++){
                expected[i]^=1;write_raw(expected,expected_size);expected[i]^=1;reopen_owner();
                /* Valid alternative canonical bytes still need exact provenance. */
                const br_result *out=(void *)1;int rc=store_query(&out);assert(rc==BR_IO||rc==BR_INVALID);assert(!out);clean();
            }
        }else if(mode==30){
            unsigned char bytes[7500];size_t n=0;raw_file("flow-owner.v1",bytes,&n);bytes[n++]=0;replace_file(bytes,n);
            check(BR_IO);assert(save()==BR_IO);clean();
        }else if(mode==31){
            unsigned char bytes[7500];size_t n=0;raw_file("flow-owner.v1",bytes,&n);bytes[24+12]^=1;replace_file(bytes,n);check(BR_IO);
        }else if(mode==32){
            assert(!fchmodat(t.dir,"flow-owner.v1",0644,0));check(BR_IO);assert(save()==BR_IO);
        }else if(mode==33){
            assert(!unlinkat(t.dir,"flow-owner.v1",0));assert(!symlinkat("flow-journal.v1",t.dir,"flow-owner.v1"));check(BR_IO);
        }else if(mode==34){
            assert(!linkat(t.dir,"flow-owner.v1",t.dir,"alias",0));check(BR_IO);
        }else if(mode==35||mode==36){
            identity_rows[0]=NULL;encode(1);fail_sync=mode==35?1:2;
            assert(save()==BR_IO);clean();assert(owner.blocked);fail_sync=0;reopen_owner();
            disk_equals(mode==35?old:expected,mode==35?old_size:expected_size);
            check(BR_INVALID); /* provenance currently expects NEW image */
        }else if(mode==37){
            binding.run++;encode(1);assert(save()==1);clean();check(BR_INVALID);disk_equals(expected,expected_size);
        }else if(mode==38){
            identity.code[0]='x';assert(save()==BR_INVALID);clean();disk_equals(old,old_size);
        }else if(mode==39){
            unsigned char invalid[8]={0};write_raw(invalid,sizeof invalid);assert(save()==BR_IO);clean();disk_equals(invalid,sizeof invalid);
        }else if(mode==40){
            owner.busy=1;const br_result *out=(void *)1;
            assert(store_query(&out)==BR_INVALID&&!out&&save()==BR_INVALID);
            owner.busy=0;clean();check(1);
        }else if(mode==41){
            assert(!unlinkat(t.dir,"flow-owner.v1",0));assert(!mkdirat(t.dir,"flow-owner.v1",0700));check(BR_IO);
        }else if(mode==42){
            assert(!fchmod(t.dir,0755));check(BR_IO);assert(!fchmod(t.dir,0700));
        }else if(mode==43){
            assert(!unlinkat(t.dir,"flow-owner.lock",0));check(BR_IO);
        }else if(mode==44){
            expected[12]='F';write_raw(expected,expected_size);expected[12]='f';
            assert(save()==BR_INVALID);clean();assert(!owner.blocked);
            assert(old_calls==2&&new_calls==1); /* refused OLD, never authorize NEW */
        }else if(mode==45){
            unsigned char bytes[7500];size_t n=0;raw_file("flow-journal.v1",bytes,&n);replace_file(bytes,n);check(BR_IO);
        }else if(mode==46||mode==47){
            br_store_close(&owner_disk);
            if(mode==46){int fd=openat(t.dir,"flow-owner.v1.tmp",O_WRONLY|O_CREAT|O_EXCL,0600);assert(fd>=0&&!close(fd));}
            else assert(!symlinkat("flow-journal.v1",t.dir,"flow-owner.v1.tmp"));
            if(mode==46){assert(!br_store_open_owner(&owner_disk,t.dir));assert(faccessat(t.dir,"flow-owner.v1.tmp",F_OK,AT_SYMLINK_NOFOLLOW)==-1);
                assert(br_flow_owner_store_init(&owner,&owner_disk,loan(),7388,current,&owner)==1);check(1);}
            else assert(br_store_open_owner(&owner_disk,t.dir)==-1);
        }else assert(0);
    }
    br_store_close(&owner_disk);br_store_close(&box_disk);br_store_close(&t.store);close(t.dir);
    puts("original owner private store: pass");return 0;
}
