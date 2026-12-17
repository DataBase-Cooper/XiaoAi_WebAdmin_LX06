/* Host test seams and resource runner, never linked into production. */
#define _GNU_SOURCE
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
static int fault;
void upload_test_fault(int mode) { fault=mode; }
static void *upload_malloc(size_t n) { return fault==1?NULL:malloc(n); }
static void *upload_calloc(size_t n,size_t m) { return fault==2?NULL:calloc(n,m); }
#define malloc upload_malloc
#define calloc upload_calloc
#include "upload-declaration.c"
#undef malloc
#undef calloc
size_t upload_test_size(void) { return sizeof(struct upload_declaration); }
size_t upload_test_extent(const struct upload_declaration *d) { return d->header_bytes; }
size_t upload_test_normalized(const struct upload_declaration *d) { return d->normalized_bytes; }
const struct cfg *upload_test_config(const struct upload_declaration *d) { return &d->config; }
const struct decl_table *upload_test_table(const struct upload_declaration *d) { return &d->table; }
int upload_test_owned(const struct upload_declaration *d) { return d->table.source==&d->config; }

#ifdef UPLOAD_DECL_RUNNER
#define CHECK(c) do { if(!(c)) { fprintf(stderr,"check failed line %d\n",__LINE__); return 1; } } while(0)
int main(int argc,char **argv) {
    CHECK(argc==2);
    FILE *f=fopen(argv[1],"rb"); CHECK(f && !fseek(f,0,SEEK_END));
    long length=ftell(f); CHECK(length>0 && !fseek(f,0,SEEK_SET));
    unsigned char *raw=malloc((size_t)length); CHECK(raw);
    CHECK(fread(raw,1,(size_t)length,f)==(size_t)length && !fclose(f));
    struct upload_declaration *d=malloc(sizeof(*d)), *saved=malloc(sizeof(*saved));
    CHECK(d && saved);
    for(int i=0;i<50;i++) {
        CHECK(!upload_decl_parse(raw,(size_t)length,"qishui",d));
        CHECK(upload_test_owned(d));
        CHECK(d->table.count[0]==280 && d->table.count[1]==280 &&
              d->table.count[2]==224 && d->table.count[3]==292);
        for(int s=0;s<DECL_SCOPES;s++) {
            struct lx06_match_result r;
            CHECK(!decl_match(&d->table,(enum decl_scope)s,"fixture.sh","点播晴天",&r));
            CHECK(r.kind==LX06_MATCH_TEMPLATE && r.index==223);
        }
        struct lx06_match_result r;
        CHECK(!decl_match(&d->table,DECL_CTL,"fixture.sh","别循环了",&r));
        CHECK(r.kind==LX06_MATCH_EXACT && decl_ctl_row(&d->table,(size_t)r.index));
        *saved=*d;
        for(int mode=1;mode<=2;mode++) {
            upload_test_fault(mode);
            CHECK(upload_decl_parse(raw,(size_t)length,"qishui",d)==CFG_CAPACITY);
            CHECK(!memcmp(d,saved,sizeof(*d)));
        }
        upload_test_fault(0);
        CHECK(upload_decl_parse(raw,(size_t)length,"absent",d)<0);
        CHECK(!memcmp(d,saved,sizeof(*d)));
        CHECK(upload_decl_parse((const unsigned char *)"\177ELF",4,"qishui",d)<0);
        CHECK(!memcmp(d,saved,sizeof(*d)));
    }
    free(saved); free(d); free(raw);
    puts("50 full uploads, 250 complete-domain matches, 200 atomic refusals");
    return 0;
}
#endif
