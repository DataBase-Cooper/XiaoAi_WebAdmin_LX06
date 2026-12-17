#ifndef LX06_MODEL_STORE_H
#define LX06_MODEL_STORE_H
#include <stdint.h>
#include <fcntl.h>
#include <sys/stat.h>
#include <unistd.h>
#include "model-layout.h"
#ifndef OWW_MODEL_DIR
#define OWW_MODEL_DIR "/data/wakeword"
#endif
#define OWW_PACK_FILE OWW_MODEL_DIR "/pair-v1.bin"
#define OWW_SELECTION OWW_MODEL_DIR "/pair-v1.selected"
#define OWW_PAIR_MASK (1u|(1u<<OWW_NIHAO_GUANJIA))
#include <stdio.h>
#include <string.h>
#include <sys/mman.h>
/* Keep existing DATA filenames and route indices. Every .kw can use any of them. */
#define OWW_HEAD_MASK (1u|((1u<<OWW_MODELS)-(1u<<OWW_ADDITIONAL_FIRST)))
_Static_assert(__builtin_popcount(OWW_HEAD_MASK)==8,"market capacity");
#define OWW_HEAD_WEIGHTS (768u*48u+145u*4u)
#define OWW_HEAD_MAX (80u+OWW_HEAD_WEIGHTS+65536u+32u)
extern const unsigned char *oww_pack;
extern unsigned char *SHA256(const unsigned char *,size_t,unsigned char *);

extern int oww_compact;

static inline int oww_pack_size_ok(size_t size) {
    return size == OWW_PACK_SIZE || size == OWW_COMPACT_SIZE;
}
static inline const char *oww_expected_sha(size_t size) {
    return size == OWW_COMPACT_SIZE ? OWW_COMPACT_SHA : OWW_PACK_SHA;
}
static inline int oww_digest_ok(const void *bytes, size_t size) {
    if (!oww_pack_size_ok(size)) return 0;
    const char *expected=oww_expected_sha(size);
    unsigned char digest[32];
    const char *hex="0123456789abcdef";
    if (!SHA256(bytes,size,digest)) return 0;
    for (unsigned i=0;i<32;i++) {
        if (expected[2*i]!=hex[digest[i]>>4] || expected[2*i+1]!=hex[digest[i]&15]) return 0;
    }
    return 1;
}
static inline int oww_safe_file(const struct stat *st) {
    return S_ISREG(st->st_mode) && st->st_uid==geteuid() && !(st->st_mode&0022);
}
/* Each .kw file is a complete, separately removable MLP plus an MP3 example.
 * The server binds the numeric id and title to the reviewed market entry. */
struct oww_head {
    char magic[8];
    uint32_t id, demo_size;
    char title[64];
    int8_t weights[OWW_HEAD_WEIGHTS];
    unsigned char demo[];
};
_Static_assert(sizeof(struct oww_head)==80+OWW_HEAD_WEIGHTS,"head ABI");
static inline int oww_head_slot(unsigned i) {
    return i<OWW_MODELS && (OWW_HEAD_MASK&(1u<<i));
}
/* Only pre-.kw selections in pair-v1.selected depend on the old index. */
static inline unsigned oww_pair_id(unsigned slot) {
    return slot==0 ? 1u : slot==OWW_NIHAO_GUANJIA ? 2u : 0u;
}
static inline const char *oww_pair_name(unsigned id) {
    return id==1 ? "nihao_xiaozhi" : id==2 ? "nihao_guanjia" : "";
}
static inline int oww_slot_matches(unsigned slot, const struct oww_head *h) {
    if (!oww_head_slot(slot)) return 0;
    if (h->id==1) return !strcmp(h->title,"你好小智");
    if (h->id==2) return !strcmp(h->title,"你好管家");
    return h->id>3;
}
static inline unsigned oww_head_id(const char *name) {
    if (!name || strncmp(name,"kw_",3) || name[3]<'1' || name[3]>'9') return 0;
    unsigned id=0;
    for (unsigned i=3;name[i];i++) {
        if (i>=12 || name[i]<'0' || name[i]>'9') return 0;
        id=id*10+name[i]-'0';
    }
    return id;
}
static inline void oww_head_path(char path[128],unsigned slot) {
    snprintf(path,128,OWW_MODEL_DIR "/word-%u.kw",slot);
}
#define OWW_WARM_DIR "/tmp/lx06-warmup"
#define OWW_WARM_DEPTH 8
static inline void oww_warm_path(char path[128],unsigned i,unsigned n) {
    snprintf(path,128,OWW_WARM_DIR "/slot-%u-%u.wav",i,n);
}
static inline void oww_warm_clear(unsigned i) {
    char path[128];
    for(unsigned n=0;n<OWW_WARM_DEPTH;n++){oww_warm_path(path,i,n);unlink(path);}
}
static inline int oww_head_valid(const struct oww_head *h,size_t n) {
    if (n<=sizeof(*h)+32 || n>OWW_HEAD_MAX || memcmp(h->magic,"LX06MLP1",8) ||
        !h->id || h->id>=1000000000 || h->demo_size!=n-sizeof(*h)-32 ||
        !h->title[0] || h->title[63]) return 0;
    /* Same alphabet as market.clean. Titles enter the JSON status response. */
    const unsigned char *p=(const unsigned char *)h->title;
    unsigned count=0;
    while (*p) {
        if (++count>16) return 0;
        if ((*p>='a' && *p<='z') || (*p>='A' && *p<='Z') || (*p>='0' && *p<='9')) p++;
        else {
            if (*p<0xe3 || *p>0xe9 || (p[1]&192)!=128 || (p[2]&192)!=128) return 0;
            unsigned cp=((*p&15)<<12)|((p[1]&63)<<6)|(p[2]&63);
            if (cp<0x3400 || (cp>0x4dbf && cp<0x4e00) || cp>0x9fff) return 0;
            p+=3;
        }
    }
    if (count<2) return 0;
    for (unsigned i=0;i<145;i++) {
        uint32_t value;
        memcpy(&value,h->weights+48*768+4*i,4);
        if ((value&0x7f800000)==0x7f800000) return 0;
    }
    unsigned char digest[32];
    const unsigned char *data=(const unsigned char *)h;
    return SHA256(data,n-32,digest) && !memcmp(digest,data+n-32,32);
}
/* The detector holds a snapshot until the next supervised restart. A replaced
 * slot must never cause an old recognition to use a different word's route. */
struct oww_head_cache {
    struct stat st;
    const struct oww_head *head;
    char name[16];
};
static struct oww_head_cache oww_heads[OWW_MODELS];
/* Signed WAV metadata comes from the scoring mmap, never from a later download. */
enum { OWW_WARM_TAG_SIZE = 40 };
static inline int oww_warm_tag(unsigned char *tag,unsigned slot) {
    if (slot>=OWW_MODELS) return 0;
    const struct oww_head_cache *c=&oww_heads[slot];
    if (!c->head || c->st.st_size<=(off_t)(sizeof(*c->head)+32)) return 0;
    memcpy(tag,"LXWV\x20\0\0\0",8);
    memcpy(tag+8,(const unsigned char *)c->head+c->st.st_size-32,32);
    return 1;
}

static inline int oww_warm_matches(int fd,off_t size,unsigned slot) {
    unsigned char tag[OWW_WARM_TAG_SIZE],expected[OWW_WARM_TAG_SIZE];
    return size==128044+OWW_WARM_TAG_SIZE && oww_warm_tag(expected,slot) &&
           pread(fd,tag,sizeof tag,size-sizeof tag)==(ssize_t)sizeof tag &&
           !memcmp(tag,expected,sizeof tag);
}

#ifndef LX06_MODEL_MARKET
static int oww_heads_locked,oww_heads_changed;
#endif
static inline const struct oww_head *oww_head_at(unsigned i) {
    if (!oww_head_slot(i)) return NULL;
    struct oww_head_cache *c=&oww_heads[i];
    char path[128];
    oww_head_path(path,i);
    struct stat st;
    int found=!lstat(path,&st) && oww_safe_file(&st) && st.st_size>(off_t)(sizeof(struct oww_head)+32) &&
              st.st_size<=(off_t)OWW_HEAD_MAX;
    if (!found && !c->head) return NULL;
    if (found && c->head && st.st_dev==c->st.st_dev && st.st_ino==c->st.st_ino &&
        st.st_size==c->st.st_size && st.st_ctim.tv_sec==c->st.st_ctim.tv_sec &&
        st.st_ctim.tv_nsec==c->st.st_ctim.tv_nsec) return c->head;
#ifndef LX06_MODEL_MARKET
    if (oww_heads_locked) {oww_heads_changed=1;return NULL;}
#endif
    if (c->head) munmap((void *)c->head,c->st.st_size);
    memset(c,0,sizeof(*c));
    if (!found) return NULL;
    int fd=open(path,O_RDONLY|O_CLOEXEC|O_NOFOLLOW|O_NONBLOCK);
    if (fd<0) return NULL;
    void *data=MAP_FAILED;
    if (!fstat(fd,&c->st) && oww_safe_file(&c->st) && c->st.st_size==st.st_size &&
        st.st_ino==c->st.st_ino && st.st_dev==c->st.st_dev)
        data=mmap(NULL,st.st_size,PROT_READ,MAP_PRIVATE,fd,0);
    close(fd);
    if (data==MAP_FAILED) return NULL;
    if (!oww_head_valid(data,st.st_size) || !oww_slot_matches(i,data)) {munmap(data,st.st_size);return NULL;}
    c->head=data;
    if (c->head->id<=2) strcpy(c->name,oww_pair_name(c->head->id));
    else snprintf(c->name,sizeof(c->name),"kw_%u",c->head->id);
    return c->head;
}
#ifndef LX06_MODEL_MARKET
/* Read compact templates directly from the mapped file. Avoid a second,
 * expanded copy of the bank, even for a single installed word. */
static inline int oww_negative_dot(const int8_t *query, unsigned row) {
    const unsigned char *indices=oww_pack+OWW_NEGATIVE_INDEX+16*row;
    int dot=0;
    for (unsigned i=0;i<8;i++) {
        const unsigned char *frame;
        if (oww_compact) {
            unsigned index=indices[2*i] | ((unsigned)indices[2*i+1]<<8);
            frame=oww_pack+OWW_NEGATIVE_BANK+96*index;
        } else {
            frame=oww_pack+OWW_NEGATIVE_V1+768*row+96*i;
        }
        for (unsigned j=0;j<96;j++) dot+=query[96*i+j]*(int8_t)frame[j];
    }
    return dot;
}
#endif
#ifdef LX06_MODEL_MARKET
#include <sys/mman.h>
/* Web88 rechecks changes without hashing the entire pack on every status request. */
static inline int oww_pack_verified(const struct stat *st) {
    static struct stat verified;
    if (verified.st_size && verified.st_dev==st->st_dev && verified.st_ino==st->st_ino &&
        verified.st_mtim.tv_sec==st->st_mtim.tv_sec && verified.st_mtim.tv_nsec==st->st_mtim.tv_nsec &&
        verified.st_ctim.tv_sec==st->st_ctim.tv_sec && verified.st_ctim.tv_nsec==st->st_ctim.tv_nsec) return 1;
    int fd=open(OWW_PACK_FILE,O_RDONLY|O_CLOEXEC|O_NOFOLLOW|O_NONBLOCK);
    if (fd<0) return 0;
    struct stat current;
    void *pack=MAP_FAILED;
    if (!fstat(fd,&current) && oww_safe_file(&current) && current.st_size==st->st_size &&
        st->st_dev==current.st_dev && st->st_ino==current.st_ino)
        pack=mmap(NULL,current.st_size,PROT_READ,MAP_PRIVATE,fd,0);
    close(fd);
    if (pack==MAP_FAILED) return 0;
    int ok=oww_digest_ok(pack,current.st_size);
    munmap(pack,current.st_size);
    if (ok) verified=current;
    return ok;
}
#endif
static inline unsigned oww_selected_mask(void) {
    struct stat st;
    unsigned mask=0;
    int fd=open(OWW_SELECTION,O_RDONLY|O_CLOEXEC|O_NOFOLLOW|O_NONBLOCK);
    if (fd<0) return 0;
    int ok=!fstat(fd,&st) && oww_safe_file(&st) && st.st_size==sizeof(mask) &&
        read(fd,&mask,sizeof(mask))==sizeof(mask);
    close(fd);
    return ok && !(mask&~OWW_PAIR_MASK) ? mask : 0;
}
/* A missing shared pack must not let a new download overwrite existing words. */
static inline unsigned oww_stored_mask(void) {
    unsigned stored=oww_selected_mask();
    for (unsigned i=0;i<OWW_MODELS;i++)
        if (oww_head_at(i)) stored|=1u<<i;
    return stored;
}
static inline unsigned oww_installed_mask(void) {
    struct stat st;
    if (lstat(OWW_PACK_FILE,&st) || !oww_safe_file(&st) || !oww_pack_size_ok(st.st_size)) return 0;
#ifdef LX06_MODEL_MARKET
    if (!oww_pack_verified(&st)) return 0;
#endif
    return oww_stored_mask();
}
#endif
