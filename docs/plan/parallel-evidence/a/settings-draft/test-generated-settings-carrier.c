/* Host-only full carrier, original named-source and store transaction. */
#include "generated-settings-carrier-named.generated.h"
_Static_assert(GSC_SCRIPT_BYTES==CTL_FIXTURE_SCRIPT_CAP,"same existing carrier budget");
int __real_cfg_parse_script(const char *,size_t,struct cfg *,size_t *);
int __wrap_cfg_parse_script(const char *raw,size_t n,struct cfg *c,size_t *extent) {
    gs_parses++;return __real_cfg_parse_script(raw,n,c,extent);
}
int gsc_test_read(int fd,struct cfg *out) {return gsc_read_fd(fd,out);}
int gsc_test_compare(int fd) {
    struct cfg *a=malloc(sizeof(*a)),*b=malloc(sizeof(*b));
    assert(a&&b);struct stat st;assert(!fstat(fd,&st)&&st.st_size>=0);
    size_t n=(size_t)st.st_size;char *raw=malloc(n+1);assert(raw);
    assert(pread(fd,raw,n,0)==(ssize_t)n);size_t extent=0;
    int rc=cfg_parse_script(raw,n,a,&extent);
    int other=gsc_read_fd(fd,b);
    int equal=rc==other&&(rc||!memcmp(a,b,sizeof(*a)));
    rki_wipe(raw,n+1);rki_wipe(a,sizeof(*a));rki_wipe(b,sizeof(*b));
    free(raw);free(a);free(b);return equal?0:-1;
}
#ifdef GENERATED_NAMED_RUNNER
int main(int argc,char **argv) {
    assert(!gsc_inherited_main(argc,argv));
    int fd=open(argv[7],O_RDONLY|O_CLOEXEC);assert(fd>=0);
    struct cfg *out=malloc(sizeof(*out));assert(out);int initial=gsn_fds();
    for(int loop=0;loop<40;loop++) {
        decl_test_fault(0);assert(!gsc_test_compare(fd));
        decl_test_fault(2);assert(!gsc_read_fd(fd,out));
        for(int mode=101;mode<=102;mode++) {
            decl_test_fault(mode);memset(out,0x5a,sizeof(*out));
            assert(gsc_read_fd(fd,out)==CFG_CAPACITY);
            for(size_t i=0;i<sizeof(*out);i++) assert(((unsigned char *)out)[i]==0x5a);
        }
        decl_test_fault(0);assert(gsc_test_compare(fd)==0&&gsn_fds()==initial);
    }
    rki_wipe(out,sizeof(*out));free(out);assert(!close(fd));
    puts("40 full carrier parser differential/I-O/allocation cycles; FD stable");return 0;
}
#endif
