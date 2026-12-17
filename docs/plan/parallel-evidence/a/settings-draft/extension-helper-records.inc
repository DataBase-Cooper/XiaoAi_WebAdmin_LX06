/* HOST ONLY / existing PROVISIONAL(P-20261113-2110-A/2205-A).
 * Include after the original helper/web88 composition. Observe the original
 * settings namespace, including records whose script no longer exists.
 * No parser, writer, recovery, retirement or permission from mere absence. */
#ifndef LX06_EXTENSION_HELPER_RECORDS_FIXTURE
#error "helper records composition is fixture-only"
#endif
#define RHN_RECORDS 32u /* host admission budget, INCLUDING the target */
#define RHN_DIRENTS 1024u /* includes ignored entries, dot entries and lock */
struct rhn_entry { char name[65]; struct wc_blob record; };
struct rhn_work {
    struct rhn_entry entries[RHN_RECORDS-1];
    size_t count;
    int begun,checking,failed;
    rhf_owner_check owner;
    void *ctx;
};
static struct rhn_work *rhn_active;
/* Names use ORIGINAL settings_name, not the more restrictive web script
 * catalog. Only its exact <settings_name>.json namespace is a record. */
static int rhn_names(int store,const char *target,char names[RHN_RECORDS-1][65],size_t *count) {
    int fd=openat(store,".",O_RDONLY|O_DIRECTORY|O_NOFOLLOW|O_CLOEXEC);
    DIR *dir=fd<0?NULL:fdopendir(fd);
    if(!dir) {if(fd>=0) close(fd);return -1;}
    *count=0;size_t visits=0;int rc=-1;
    for(;;) {
        errno=0;struct dirent *de=readdir(dir);
        if(!de) {if(!errno) rc=0;break;}
        if(++visits>RHN_DIRENTS) break;
        size_t n=strlen(de->d_name);
        if(n<=5||n>69||strcmp(de->d_name+n-5,".json")) continue;
        char name[65];memcpy(name,de->d_name,n-5);name[n-5]=0;
        if(!settings_name(name)||!strcmp(name,target)) continue;
        if(*count>=RHN_RECORDS-1) break;
        strcpy(names[(*count)++],name);
    }
    if(closedir(dir)) rc=-1;
    if(rc) return -1;
    for(size_t i=1;i<*count;i++) {
        char name[65];strcpy(name,names[i]);size_t j=i;
        while(j&&strcmp(names[j-1],name)>0) {strcpy(names[j],names[j-1]);j--;}
        strcpy(names[j],name);
    }
    return 0;
}
static int rhn_current(struct rhn_work *w,int dir,int lock,const char *target) {
    if(!w||w!=rhn_active||w->failed||cfg_store_lock_valid(dir,lock)||rhm_view_current()) return -1;
    char names[RHN_RECORDS-1][65];size_t count;
    if(rhn_names(dir,target,names,&count)||count!=w->count) return -1;
    for(size_t i=0;i<count;i++) {
        char file[80];snprintf(file,sizeof(file),"%.64s.json",names[i]);
        if(strcmp(names[i],w->entries[i].name)||wc_blob_current(dir,file,&w->entries[i].record)) return -1;
    }
    return cfg_store_lock_valid(dir,lock)||rhm_view_current()?-1:0;
}
static int rhn_begin(struct rhn_work *w,int dir,int lock,const char *target) {
    char names[RHN_RECORDS-1][65];
    if(rhn_names(dir,target,names,&w->count)) return -1;
    for(size_t i=0;i<w->count;i++) {
        struct rhn_entry *e=&w->entries[i];strcpy(e->name,names[i]);
        char file[80],raw[CFG_BYTES+1];snprintf(file,sizeof(file),"%s.json",e->name);
        /* ORIGINAL strict record reader + ORIGINAL envelope codecs. The blob
         * reader additionally retains exact bytes, stat identity and absence
         * changes. Never log or expose the record/envelope contents. */
        int bad=wc_blob_capture(dir,file,CFG_BYTES,&e->record)||!e->record.present||
            cfg_store_read(dir,e->name,raw)!=1||strlen(raw)!=e->record.size||
            memcmp(raw,e->record.bytes,e->record.size)||rkm_classify(raw)!=0;
        rki_wipe(raw,sizeof(raw));if(bad) return -1;
    }
    if(rhn_current(w,dir,lock,target)) return -1;
    w->begun=1;return 0;
}
static int rhn_owner(int dir,int lock,const char *name,void *ctx) {
    struct rhn_work *w=rhn_active;
    if(!w||ctx!=w||w->failed||w->checking) {if(w) w->failed=1;return -1;}
    w->checking=1;
    int bad=(!w->begun&&rhn_begin(w,dir,lock,name))||rhn_current(w,dir,lock,name)||
        w->owner(dir,lock,name,w->ctx)||rhn_current(w,dir,lock,name)||w->failed;
    w->checking=0;if(bad) w->failed=1;return bad?-1:0;
}
static int rhn_call(int argc,char **argv,const struct rhm_dependencies *deps,
        int (*original)(int,char **),rhf_owner_check owner,void *ctx) {
    if(rhn_active) {rhn_active->failed=1;return 2;}
    if(!owner||owner==rhn_owner) return 2;
    struct rhn_work *w=calloc(1,sizeof(*w));if(!w) return 2;
    w->owner=owner;w->ctx=ctx;rhn_active=w;
    int rc=rhm_call(argc,argv,deps,original,rhn_owner,w);
    /* Preserve original commit/uncertainty. No post-commit recheck or retry. */
    for(size_t i=0;i<RHN_RECORDS-1;i++) wc_blob_release(&w->entries[i].record);
    rhn_active=NULL;rki_wipe(w,sizeof(*w));free(w);return rc;
}
