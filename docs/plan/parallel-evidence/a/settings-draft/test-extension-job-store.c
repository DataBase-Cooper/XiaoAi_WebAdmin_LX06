#ifndef LX06_EXTENSION_JOB_STORE_FIXTURE
#error "job association tests are fixture-only"
#endif
/* Reuse the original helper, codec, test faults and trusted guard seam. */
#include "test-extension-intent-store.c"
#include "extension-job-store.inc"

int rkj_test_encode(const struct rkd_intent *v,const struct lk_job_info *job,char *out) {
    struct rkj_record record={*v,*job};return rkj_encode(&record,out);
}
int rkj_test_decode(const char *raw,struct rkd_intent *v,struct lk_job_info *job) {
    struct rkj_record record;int rc=rkj_decode(raw,&record);
    if(!rc) {*v=record.intent;*job=record.job;}
    rki_wipe(&record,sizeof(record));return rc;
}
int rkj_test_read(int dir,int lock,const char *script,struct rkd_intent *v,
                  struct lk_job_info *job,int limit) {
    guard_limit=limit;guard_calls=0;test_dir=dir;test_script=script;
    struct rki_owner owner={dir,lock,script,test_guard,&guard_limit,0,0};
    struct rkj_record record;int rc=rkj_reopen(&owner,&record);
    if(rc==1) {*v=record.intent;*job=record.job;}
    rki_wipe(&record,sizeof(record));return rc;
}
int rkj_test_save(int dir,int lock,const char *script,const char *expected,
                  const struct rkd_intent *v,const struct lk_job_info *job,int limit,int injected) {
    fault=injected;guard_limit=limit;guard_calls=0;write_calls=0;test_dir=dir;test_script=script;
    struct rkj_owner owner={{dir,lock,script,test_guard,&guard_limit,0,0},expected,v,job,0,0};
    int rc=rkj_associate(&owner);
    assert(owner.attempted&&owner.transaction_result==(rc==0?0:rc==2?1:-1));
    assert(rkj_associate(&owner)==1); /* no second transaction on this owner */
    fault=0;return rc;
}
void rkj_test_sample_job(const struct rkd_intent *v,struct lk_job_info *job) {
    memset(job,0,sizeof(*job));job->pid=INT32_MAX;job->start_ticks=UINT64_MAX;
    job->uid=v->start.flags&LK_ROOT?0:LK_UID_BASE+LK_MAX_SLOTS-1;
    strcpy(job->name,v->start.name);
}
#ifdef RKJ_NATIVE
int main(void) {
    char root[]="/tmp/lane-a-job-store-XXXXXX";assert(mkdtemp(root));
    int dir=open(root,O_RDONLY|O_DIRECTORY|O_CLOEXEC);assert(dir>=0);
    int lock=openat(dir,".lock",O_WRONLY|O_CREAT|O_EXCL|O_CLOEXEC,0600);assert(lock>=0);
    struct rkd_intent v,out;rki_test_sample(&v);
    struct lk_job_info job,read;rkj_test_sample_job(&v,&job);
    char before[CFG_BYTES+1],encoded[CFG_BYTES+1];
    assert(!rkj_test_encode(&v,&job,encoded));size_t truncated=strlen(encoded);
    for(size_t i=0;i<truncated;i++) {
        char saved=encoded[i];encoded[i]=0;memset(&out,0xa5,sizeof(out));memset(&read,0xa5,sizeof(read));
        struct rkd_intent old=out;struct lk_job_info oldjob=read;
        assert(rkj_test_decode(encoded,&out,&read)<0&&!memcmp(&old,&out,sizeof(out))&&
               !memcmp(&oldjob,&read,sizeof(read)));encoded[i]=saved;
    }
    for(int i=0;i<24;i++) {
        assert(!unlinkat(dir,"example.sh.json",0)||errno==ENOENT);
        assert(!rki_test_save(dir,lock,"example.sh",&v,0,0));
        assert(cfg_store_read(dir,"example.sh",before)==1);
        int injected=i%3==1?2:i%3==2?1:0;
        int rc=rkj_test_save(dir,lock,"example.sh",before,&v,&job,0,injected);
        assert(rc==(injected==2?2:injected==1?1:0));
        int found=rkj_test_read(dir,lock,"example.sh",&out,&read,0);
        if(injected==1) {
            assert(found<0&&rki_test_read(dir,lock,"example.sh",&out,0)==1);
        } else {
            assert(found==1&&!memcmp(&v,&out,sizeof(v))&&!memcmp(&job,&read,sizeof(job)));
            assert(rki_test_read(dir,lock,"example.sh",&out,0)<0);
        }
        /* A NEW storage owner cannot overwrite v2. Pre-rename refusal keeps
         * v1; forbidding a new live call there belongs to the phase gate,
         * which this storage-only test deliberately does not manufacture. */
        if(injected!=1) assert(rkj_test_save(dir,lock,"example.sh",before,&v,&job,0,0)==1);
        assert(rki_test_save(dir,lock,"example.sh",&v,0,0)==1);
    }
    assert(!unlinkat(dir,"example.sh.json",0)&&!unlinkat(dir,".lock",0));
    assert(!close(lock)&&!close(dir)&&!rmdir(root));
    printf("job_store_native=1 cycles=24 durable=8 uncertain=8 rejected=8 replay=0 truncated=%zu\n",truncated);
    return 0;
}
#endif
