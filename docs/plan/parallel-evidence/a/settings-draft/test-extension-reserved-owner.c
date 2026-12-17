/* HOST ONLY: exact retained owner rejects an invalid declaration without a
 * published revision, partial view, retained FD or modified record. */
#ifndef LX06_EXTENSION_RESERVED_SCHEMA_FIXTURE
#error "reserved owner runner is fixture-only"
#endif
#define _GNU_SOURCE
#include <assert.h>
#include <dirent.h>
#include <fcntl.h>
#include <stdio.h>
#include <string.h>
#include <unistd.h>
struct ctl_revision;
int ctl_owner_load(int,const char *,struct ctl_revision **,char *);
static int descriptor_count(void) {
    DIR *d=opendir("/proc/self/fd");assert(d);int n=0;
    while(readdir(d)) n++;
    assert(!closedir(d));return n;
}
int main(int argc,char **argv) {
    assert(argc==3);
    int scripts=open(argv[1],O_RDONLY|O_DIRECTORY|O_CLOEXEC|O_NOFOLLOW);
    assert(scripts>=0);
    int before=descriptor_count();
    for(int i=0;i<100;i++) {
        struct ctl_revision *revision=NULL;
        char out[8193],saved[8193];memset(out,0x5a,sizeof(out));
        memcpy(saved,out,sizeof(out));
        assert(ctl_owner_load(scripts,argv[2],&revision,out)<0);
        assert(!revision&&!memcmp(out,saved,sizeof(out)));
        assert(descriptor_count()==before);
    }
    assert(!close(scripts));
    puts("original_owner_rejected=100 output_untouched=1 fd_stable=1");return 0;
}
