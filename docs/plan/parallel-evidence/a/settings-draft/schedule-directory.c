#define _GNU_SOURCE
#include "app-schedule-directory.h"
#include <errno.h>
#include <fcntl.h>
#include <openssl/sha.h>
#include <stddef.h>
#include <sys/file.h>
#include <sys/syscall.h>
#include <unistd.h>

#include "app-schedule-directory-scan.h"
#define DIRECTORY_TASKS 32u
struct eo_schedule_directory {
    int directory[3],parent[3],empty_lock,ready,borrowed;
    char entry[3][256];struct stat anchor[3],empty_lock_stat;
    unsigned char snapshot[3][32];
    size_t count,tasks,encoded;
    struct { char script[65];struct eo_owner *owner;struct eo_saved_source source; } slots[32];
    struct eo_owner *empty_owner;struct eo_saved_source empty_source;
};
/* Same eligible-name syntax as webd app_name_safe; ELF names need no suffix. */
int eo_schedule_filename(const char *script,char out[80]){
    if(!out||!directory_script(script))return -1;
    size_t n=strlen(script);memcpy(out,script,n);memcpy(out+n,".json",6);return 1;
}
static int directory_anchor(const struct eo_schedule_directory *d,unsigned i){
    struct stat a,b,p;
    return !fstat(d->parent[i],&p)&&S_ISDIR(p.st_mode)&&
        ((p.st_uid==geteuid()&&!(p.st_mode&0022))||
         ((p.st_uid==0||p.st_uid==geteuid())&&(p.st_mode&S_ISVTX)))&&
        !fstat(d->directory[i],&a)&&S_ISDIR(a.st_mode)&&a.st_uid==geteuid()&&!(a.st_mode&0022)&&
        !fstatat(d->parent[i],d->entry[i],&b,AT_SYMLINK_NOFOLLOW)&&
        directory_same(&a,&b,0)&&directory_same(&a,&d->anchor[i],0);
}
static int directory_scan_anchor(void *context,unsigned i){return directory_anchor(context,i);}
static int directory_snapshot(struct eo_schedule_directory *d,unsigned i,unsigned char out[32],
    struct directory_names *keep,size_t *encoded){
    struct directory_access access={.context=d,.anchor=directory_scan_anchor};
    memcpy(access.directory,d->directory,sizeof access.directory);
    return directory_scan_snapshot(&access,i,out,keep,encoded);
}
static struct eo_saved_source *directory_donor(const struct eo_schedule_directory *d){
    if(d->empty_source.active)return (struct eo_saved_source *)&d->empty_source;
    return d->count?(struct eo_saved_source *)&d->slots[0].source:NULL;
}
static int directory_tasks(void *context,const struct eo_view *view,const struct eo_origin *origin){
    (void)origin;size_t *count=context;*count=0;
    if(view->schedules<0)return -1;int items=view->schedules;
    if(items<0||view->nodes[items].kind!=EO_ARRAY)return -1;
    for(int i=view->nodes[items].child;i>=0;i=view->nodes[i].next)(*count)++;
    return 1;
}
int eo_schedule_directory_current(const struct eo_schedule_directory *constant){
    struct eo_schedule_directory *d=(struct eo_schedule_directory *)constant;
    if(!d||!d->ready||d->count>32||d->tasks>32||d->encoded>DIRECTORY_CONFIG_BYTES)return 0;
    for(unsigned i=0;i<3;i++){unsigned char now[32];size_t bytes=0;
        if(!directory_snapshot(d,i,now,NULL,&bytes)||memcmp(now,d->snapshot[i],32)||
           (i==2&&bytes!=d->encoded))return 0;}
    struct eo_saved_source *donor=directory_donor(d);
    if(donor){if(eo_saved_current(donor,&donor->owner->origin)!=1)return 0;}
    else {struct stat a,b;if(d->empty_lock<0||fstat(d->empty_lock,&a)||
        fstatat(d->directory[1],".lock",&b,AT_SYMLINK_NOFOLLOW)||
        !directory_same(&a,&d->empty_lock_stat,1)||!directory_same(&a,&b,1))return 0;}
    for(size_t k=0;k<d->count;k++)if(eo_saved_current(&d->slots[k].source,&d->slots[k].owner->origin)!=1)return 0;
    return 1;
}
int eo_schedule_directory_close(struct eo_schedule_directory *d){
    if(!d||d->borrowed)return -1;
    if(d->empty_owner&&(d->empty_owner->busy||d->empty_owner->in_flight))return -1;
    for(size_t k=0;k<d->count;k++)if(d->slots[k].owner->busy||d->slots[k].owner->in_flight)return -1;
    if(d->empty_source.active&&eo_saved_close(&d->empty_source))return -1;
    eo_free(d->empty_owner);
    for(size_t k=0;k<d->count;k++){if(d->slots[k].source.active&&eo_saved_close(&d->slots[k].source))return -1;eo_free(d->slots[k].owner);}
    for(unsigned i=0;i<3;i++){if(d->directory[i]>=0)close(d->directory[i]);if(d->parent[i]>=0)close(d->parent[i]);}
    if(d->empty_lock>=0)close(d->empty_lock);memset(d,0,sizeof(*d));free(d);return 0;
}
int eo_schedule_directory_load(struct eo_schedule_directory **out,const int directories[3],
    const int parents[3],const char *const entries[3],uint64_t revision,eo_digest digest,eo_nfc nfc,void *context,
    const struct eo_schedule_directory *old){
    if(!out||*out||!directories||!parents||!entries||!revision||!digest||!nfc)return -1;
    struct eo_schedule_directory *d=calloc(1,sizeof(*d));if(!d)return -1;
    d->empty_lock=-1;for(unsigned i=0;i<3;i++)d->directory[i]=d->parent[i]=-1;
    struct directory_names carriers={0};int ok=0;
    for(unsigned i=0;i<3;i++){
        if(!entries[i]||!*entries[i]||strlen(entries[i])>255||strchr(entries[i],'/')||
           !strcmp(entries[i],".")||!strcmp(entries[i],".."))goto done;
        strcpy(d->entry[i],entries[i]);d->directory[i]=fcntl(directories[i],F_DUPFD_CLOEXEC,3);
        d->parent[i]=fcntl(parents[i],F_DUPFD_CLOEXEC,3);
        if(d->directory[i]<0||d->parent[i]<0||fstat(d->directory[i],&d->anchor[i])||!directory_anchor(d,i))goto done;
        for(unsigned j=0;j<i;j++)if(d->anchor[i].st_dev==d->anchor[j].st_dev&&d->anchor[i].st_ino==d->anchor[j].st_ino)goto done;
    }
    /* old can donate only its original mode=2 source; never a guessed fd.
     * A stale old source cannot be used to bypass the original lock contract. */
    struct eo_saved_source *from=old?directory_donor(old):NULL;
    for(unsigned i=0;i<3;i++)if(!directory_snapshot(d,i,d->snapshot[i],i==2?&carriers:NULL,i==2?&d->encoded:NULL))goto done;
    if(!carriers.count){
        if(old&&old->ready&&old->empty_lock>=0){
            struct stat prior;if(fstat(old->directory[1],&prior)||prior.st_dev!=d->anchor[1].st_dev||prior.st_ino!=d->anchor[1].st_ino||
                !eo_schedule_directory_current(old))goto done;
            d->empty_lock=fcntl(old->empty_lock,F_DUPFD_CLOEXEC,3);
        }else d->empty_lock=openat(d->directory[1],".lock",O_RDWR|O_NOFOLLOW|O_CLOEXEC|O_NONBLOCK);
        if(d->empty_lock<0||fstat(d->empty_lock,&d->empty_lock_stat)||!directory_regular(&d->empty_lock_stat,1)||
           flock(d->empty_lock,LOCK_EX|LOCK_NB))goto done;
    }
    size_t carrier_count=carriers.count;directory_names_free(&carriers);
    for(size_t k=0;k<carrier_count;k++){
        if(directory_next(d->directory[2],0,&carriers)!=1)goto done;
        const char *filename=carriers.name;char script[65];if(!directory_carrier(filename,script))goto done;
        struct eo_owner *owner=eo_new();if(!owner)goto done;
        struct eo_saved_source *source=calloc(1,sizeof(*source));if(!source){eo_free(owner);goto done;}
        const char *names[]={script,filename,filename};
        struct eo_saved_source *donor=directory_donor(d);if(!donor)donor=from;
        int rc=donor?eo_saved_schedule_load_locked(source,owner,d->directory,d->parent,entries,names,revision,digest,nfc,context,donor):
            eo_saved_schedule_load(source,owner,d->directory,d->parent,entries,names,revision,digest,nfc,context);
        size_t tasks=0;if(rc||eo_consume(owner,&owner->origin,directory_tasks,&tasks)!=1||tasks>DIRECTORY_TASKS-d->tasks){
            if(source->active)(void)eo_saved_close(source);eo_free(owner);free(source);goto done;}
        if(tasks){
            size_t index=d->count++;d->slots[index].owner=owner;d->slots[index].source=*source;
            owner->schedule_source=&d->slots[index].source;strcpy(d->slots[index].script,script);d->tasks+=tasks;
        }else if(!directory_donor(d)){
            d->empty_owner=owner;d->empty_source=*source;owner->schedule_source=&d->empty_source;
        }else{(void)eo_saved_close(source);eo_free(owner);}
        memset(source,0,sizeof(*source));free(source);
    }
    d->ready=1;if(!eo_schedule_directory_current(d))goto done;
    *out=d;ok=1;
done:directory_names_free(&carriers);if(!ok)(void)eo_schedule_directory_close(d);return ok?1:-1;
}
size_t eo_schedule_directory_count(const struct eo_schedule_directory *d){return d&&d->ready?d->count:0;}
size_t eo_schedule_directory_tasks(const struct eo_schedule_directory *d){return d&&d->ready?d->tasks:0;}
size_t eo_schedule_directory_encoded_bytes(const struct eo_schedule_directory *d){return d&&d->ready?d->encoded:0;}
size_t eo_schedule_directory_retained_bytes(const struct eo_schedule_directory *d){
    return d&&d->ready?sizeof(*d)+(d->count+(d->empty_owner?1:0))*(sizeof(struct eo_owner)+eo_view_bytes()):0;
}
int eo_schedule_directory_at(const struct eo_schedule_directory *d,size_t i,const char **script,
    struct eo_owner **owner,struct eo_saved_source **source){
    if(!d||!d->ready||i>=d->count||!script||!owner||!source)return -1;
    *script=d->slots[i].script;*owner=d->slots[i].owner;*source=(struct eo_saved_source *)&d->slots[i].source;return 1;
}
int eo_schedule_directory_retain(struct eo_schedule_directory *d){
    if(!d||d->borrowed||!eo_schedule_directory_current(d))return -1;d->borrowed=1;return 1;
}
int eo_schedule_directory_unretain(struct eo_schedule_directory *d){
    if(!d||!d->borrowed)return -1;d->borrowed=0;return 1;
}
