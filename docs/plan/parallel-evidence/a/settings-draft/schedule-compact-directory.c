#define _GNU_SOURCE
#include "app-schedule-compact-directory.h"
#include "app-schedule-directory-scan.h"
struct eo_compact_schedule_directory {
    struct eo_compact_schedule_root *root;
    unsigned char snapshot[3][32];size_t encoded;int ready,borrowed,busy;
};
_Static_assert(sizeof(struct eo_compact_schedule_directory)<=144,"compact complete directory scope");
static int compact_directory_anchor(void *context,unsigned i){
    return i<3&&eo_compact_schedule_root_current(context)==1;
}
static int compact_directory_access(struct eo_compact_schedule_directory *d,struct directory_access *access){
    if(!d||!d->root||eo_compact_schedule_root_current(d->root)!=1)return 0;
    access->context=d->root;access->anchor=compact_directory_anchor;
    for(unsigned i=0;i<3;i++)if((access->directory[i]=eo_compact_schedule_root_directory(d->root,i))<0)return 0;
    return 1;
}
static int compact_directory_check(struct eo_compact_schedule_directory *d){
    if(!d||!d->ready)return 0;
    struct directory_access access;if(!compact_directory_access(d,&access))return 0;
    for(unsigned i=0;i<3;i++){
        unsigned char now[32];size_t encoded=0;
        if(!directory_scan_snapshot(&access,i,now,NULL,&encoded)||memcmp(now,d->snapshot[i],32)||
           (i==2&&encoded!=d->encoded))return 0;
    }return 1;
}
int eo_compact_schedule_directory_load(struct eo_compact_schedule_root *root,
    eo_compact_schedule_script_load load,void *context,struct eo_compact_schedule_directory **out){
    if(!root||!load||!out||*out||eo_compact_schedule_root_retain(root)!=1)return -1;
    struct eo_compact_schedule_directory *d=calloc(1,sizeof(*d));
    if(!d){(void)eo_compact_schedule_root_unretain(root);return -1;}d->root=root;d->busy=1;
    struct directory_access access;int ok=0;struct directory_names names={0};
    if(!compact_directory_access(d,&access))goto done;
    for(unsigned i=0;i<3;i++)if(!directory_scan_snapshot(&access,i,d->snapshot[i],i==2?&names:NULL,i==2?&d->encoded:NULL))goto done;
    size_t carriers=names.count;directory_names_free(&names);
    for(size_t i=0;i<carriers;i++){
        char script[65];
        if(directory_next(access.directory[2],0,&names)!=1||!directory_carrier(names.name,script)||load(context,root,script)!=1)goto done;
    }
    d->ready=1;if(!compact_directory_check(d))goto done;
    d->busy=0;*out=d;ok=1;
done:
    directory_names_free(&names);
    if(!ok){(void)eo_compact_schedule_root_unretain(root);memset(d,0,sizeof(*d));free(d);}return ok?1:-1;
}
int eo_compact_schedule_directory_current(void *context){
    struct eo_compact_schedule_directory *d=context;if(!d||d->busy)return 0;
    d->busy=1;int current=compact_directory_check(d);d->busy=0;return current;
}
int eo_compact_schedule_directory_retain(void *context){
    struct eo_compact_schedule_directory *d=context;
    if(!d||d->borrowed||eo_compact_schedule_directory_current(d)!=1)return -1;d->borrowed=1;return 1;
}
int eo_compact_schedule_directory_unretain(void *context){
    struct eo_compact_schedule_directory *d=context;if(!d||d->busy||!d->borrowed)return -1;d->borrowed=0;return 1;
}
int eo_compact_schedule_directory_close(struct eo_compact_schedule_directory **pointer){
    if(!pointer||!*pointer)return -1;struct eo_compact_schedule_directory *d=*pointer;
    if(d->busy||d->borrowed||eo_compact_schedule_root_unretain(d->root)!=1)return -1;
    memset(d,0,sizeof(*d));free(d);*pointer=NULL;return 1;
}
size_t eo_compact_schedule_directory_bytes(const struct eo_compact_schedule_directory *d){return d?sizeof(*d):0;}
size_t eo_compact_schedule_directory_encoded(const struct eo_compact_schedule_directory *d){return d&&d->ready?d->encoded:0;}
