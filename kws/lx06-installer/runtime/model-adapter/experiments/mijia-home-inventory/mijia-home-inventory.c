/* SPDX-License-Identifier: AGPL-3.0-only */
/* Convert a complete read-only cloud snapshot to the LX06 catalog format.
 * Transport and authorization are separate. No identifiers leave this process. */
#include "json.h"
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#pragma GCC diagnostic push
#pragma GCC diagnostic ignored "-Wunused-function"
#include "../../../../hooks/wakeword/wake_pinyin.c"
#pragma GCC diagnostic pop

enum { INPUT_MAX=192*1024, ROWS=256, PAGES=16, NAME=97, ID=65, OUTPUT_MAX=16*1024-1 };
static char input[INPUT_MAX+1];
static xz_json_doc doc;
static struct { char id[ID], room[NAME]; } rooms[ROWS];
static struct { char id[ID], name[NAME]; const char *status; } entries[ROWS];
static size_t room_count, entry_count;

static int is(int t,xz_json_type type) { return t>=0 && doc.tokens[t].type==type; }
static int key(int t,const char *name) { return xz_json_object_get(&doc,t,name); }
static int first(int t) { return t<0 ? -1 : doc.tokens[t].first_child; }
static int next(int t) { return doc.tokens[t].next_sibling; }
static int literal(int t,const char *s) {
    return is(t,XZ_JSON_PRIMITIVE) && doc.tokens[t].end-doc.tokens[t].start==strlen(s) &&
        !memcmp(input+doc.tokens[t].start,s,strlen(s));
}
static int object_result(int t) {
    int v=key(t,"result");
    return literal(key(t,"code"),"0") && is(v,XZ_JSON_OBJECT) ? v : -1;
}
static int decode(int t,char *out,size_t cap) {
    if (!is(t,XZ_JSON_STRING)) return 0;
    size_t end=doc.tokens[t].end;
    for (size_t i=doc.tokens[t].start;i<end;++i) {
        if (doc.source[i]!='\\') continue;
        if (++i>=end) return 0;
        if (doc.source[i]=='u') {
            unsigned cp;
            if (end-i<5 || xz_json_hex4(doc.source+i+1,&cp) || !cp || (cp>=0xd800 && cp<=0xdfff)) return 0;
            i+=4;
        }
    }
    return xz_json_decode_token(&doc,t,out,cap)==0;
}
static int identifier(int t,char out[ID],int empty) {
    if (is(t,XZ_JSON_STRING)) {
        if (!decode(t,out,ID)) return 0;
    } else if (is(t,XZ_JSON_PRIMITIVE)) {
        size_t n=doc.tokens[t].end-doc.tokens[t].start;
        if (n>=ID) return 0;
        memcpy(out,input+doc.tokens[t].start,n); out[n]=0;
        return n && strspn(out,"0123456789")==n;
    } else return 0;
    return (*out || empty) && out[strspn(out,"0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ._:-")]==0;
}

/* Valid UTF-8; refuse controls, line breaks and direction overrides in names. */
static int name(int t,char out[NAME]) {
    if (!decode(t,out,NAME) || !*out) return 0;
    const unsigned char *p=(const unsigned char *)out;
    while (*p) {
        unsigned c=*p++, n=0, min=0;
        if (c>=0xc2 && c<=0xdf) { c&=31; n=1; min=0x80; }
        else if (c>=0xe0 && c<=0xef) { c&=15; n=2; min=0x800; }
        else if (c>=0xf0 && c<=0xf4) { c&=7; n=3; min=0x10000; }
        else if (c>=0x80) return 0;
        for (; n; --n,++p) { if ((*p&0xc0)!=0x80) return 0; c=(c<<6)|(*p&63); }
        if (c<min || c<32 || (c>=127 && c<=159) || (c>=0xd800 && c<=0xdfff) ||
            (c>=0x2028 && c<=0x202e) || (c>=0x2066 && c<=0x2069) || c>0x10ffff) return 0;
    }
    return 1;
}

static int load_rooms(int home) {
    int list=key(home,"roomlist");
    if (list<0) return 1;
    if (!is(list,XZ_JSON_ARRAY)) return 0;
    for (int r=first(list);r>=0;r=next(r)) {
        char label[NAME]; int dids=key(r,"dids");
        if (!name(key(r,"name"),label) || (dids>=0 && !is(dids,XZ_JSON_ARRAY))) return 0;
        for (int d=first(dids);d>=0;d=next(d)) {
            char id[ID]; size_t k=0;
            if (!identifier(d,id,0)) return 0;
            while (k<room_count && strcmp(rooms[k].id,id)) ++k;
            if (k<room_count) { if (strcmp(rooms[k].room,label)) return 0; continue; }
            if (room_count==ROWS) return 0;
            strcpy(rooms[k].id,id); strcpy(rooms[k].room,label); ++room_count;
        }
    }
    return 1;
}

static int add_entry(int t) {
    char id[ID], label[NAME]; const char *room="";
    if (entry_count==ROWS || !identifier(key(t,"did"),id,0) || !name(key(t,"name"),label)) return 0;
    for (size_t k=0;k<entry_count;++k) if (!strcmp(entries[k].id,id)) return 0;
    for (size_t k=0;k<room_count;++k) if (!strcmp(rooms[k].id,id)) { room=rooms[k].room; break; }
    if (*room && !strncmp(label,room,strlen(room))) room="";
    int n=snprintf(entries[entry_count].name,NAME,"%s%s",room,label);
    if (n<0 || n>=NAME) return 0;
    int online=key(t,"isOnline");
    if (online>=0 && !literal(online,"true") && !literal(online,"false") && !literal(online,"null")) return 0;
    entries[entry_count].status=literal(online,"true") ? "online" : literal(online,"false") ? "offline" : "unknown";
    strcpy(entries[entry_count].id,id);
    ++entry_count;
    return 1;
}

static int collect(void) {
    const char *groups[]={"homelist","share_home_list"};
    int root=doc.root, cloud=object_result(key(root,"homes")), pages=key(root,"pages"), home=-1;
    char chosen[ID];
    if (cloud<0 || !is(pages,XZ_JSON_ARRAY) || !identifier(key(root,"home_id"),chosen,0)) return 0;
    if (key(cloud,"has_more")>=0 && !literal(key(cloud,"has_more"),"false")) return 0;
    for (size_t g=0;g<sizeof(groups)/sizeof(groups[0]);++g) {
        int a=key(cloud,groups[g]);
        if (a>=0 && !is(a,XZ_JSON_ARRAY)) return 0;
        for (int t=first(a);t>=0;t=next(t)) {
            char id[ID];
            if (!identifier(key(t,"id"),id,0)) return 0;
            if (!strcmp(id,chosen)) { if (home>=0) return 0; home=t; }
        }
    }
    if (home<0 || !load_rooms(home)) return 0;
    char cursor[ID]="", seen[PAGES][ID]; size_t count=0;
    int has_more=1;
    for (int page=first(pages);page>=0;page=next(page)) {
        char id[ID], start[ID];
        int result=object_result(key(page,"reply")), rows=key(result,"device_info");
        if (!has_more || count==PAGES || !identifier(key(page,"home_id"),id,0) || strcmp(chosen,id) ||
            !identifier(key(page,"start_did"),start,1) || strcmp(cursor,start) || !is(rows,XZ_JSON_ARRAY)) return 0;
        strcpy(seen[count++],start);
        for (int t=first(rows);t>=0;t=next(t)) if (!add_entry(t)) return 0;
        int more=key(result,"has_more");
        if (!literal(more,"true") && !literal(more,"false")) return 0;
        has_more=literal(more,"true");
        if (has_more) {
            if (first(rows)<0 || !identifier(key(result,"max_did"),cursor,0)) return 0;
            for (size_t k=0;k<count;++k) if (!strcmp(seen[k],cursor)) return 0;
        }
    }
    if (has_more) return 0;
    size_t bytes=sizeof("LX06-HOME-1\n")-1;
    for (size_t i=0;i<entry_count;++i) {
        for (size_t j=0;j<i;++j) if (!strcmp(entries[i].name,entries[j].name)) return 0;
        bytes+=strlen(entries[i].name)+sizeof("\tnone\t-\t-\t\n")-1+strlen(entries[i].status);
    }
    return bytes<=OUTPUT_MAX;
}

/* Internal URLs travel over pipes to curl's config. The browser receives
 * the Xiaomi-issued PNG and never receives the polling URL. */
static int qr_url(int t,const char *prefix,char out[2049]) {
    size_t base=strlen(prefix);
    if (!decode(t,out,2049) || strncmp(out,prefix,base) || !out[base]) return 0;
    const char *allowed="ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789._~-?&=+%:/,;!*()[]";
    return out[strspn(out,allowed)]==0;
}

static int qr_account(const char *mode,size_t n) {
    size_t offset=0;
    const char guard[]="&&&START&&&";
    if (n>=sizeof(guard)-1 && !memcmp(input,guard,sizeof(guard)-1)) offset=sizeof(guard)-1;
    if (xz_json_parse(&doc,input+offset,n-offset)) return 0;
    if (!strcmp(mode,"qr-location")) {
        char location[2049];
        if (!qr_url(key(doc.root,"location"),"https://account.xiaomi.com/fe/service/login?",location)) return 0;
        printf("https://account.xiaomi.com/longPolling/loginUrl?%s&theme=&bizDeviceType=&_hasLogo=false&_qrsize=160\n",
            strchr(location,'?')+1);
        return 1;
    }
    char image[2049], poll[2049]; int code;
    if (xz_json_get_int(&doc,doc.root,"code",&code) || code ||
        !qr_url(key(doc.root,"qr"),"https://account.xiaomi.com/pass/qr/login?",image) ||
        !qr_url(key(doc.root,"lp"),"https://c3.lp.account.xiaomi.com/lp/s?",poll)) return 0;
    puts(image);
    return 1;
}

static uint32_t png_u32(const unsigned char *p) {
    return (uint32_t)p[0]<<24 | (uint32_t)p[1]<<16 | (uint32_t)p[2]<<8 | p[3];
}

static int qr_png(size_t n) {
    const unsigned char *buf=(const unsigned char *)input;
    static const unsigned char signature[]={137,80,78,71,13,10,26,10};
    if (n<45 || n>4608 || memcmp(buf,signature,sizeof(signature))) return 0;
    if (png_u32(buf+8)!=13 || memcmp(buf+12,"IHDR",4)) return 0;
    uint32_t w=png_u32(buf+16),h=png_u32(buf+20);
    if (w!=h || w<100 || w>240 || buf[26] || buf[27] || buf[28]>1) return 0;
    size_t at=8;
    int data=0, complete=0;
    while (n-at>=12) {
        uint32_t len=png_u32(buf+at);
        if (len>n-at-12) return 0;
        if (!memcmp(buf+at+4,"IDAT",4) && len) data=1;
        if (!memcmp(buf+at+4,"IEND",4)) {
            if (len || n-at!=12) return 0;
            complete=1;
            break;
        }
        at+=12+len;
    }
    if (!data || !complete) return 0;
    static const char b64[]="ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/";
    fputs("{\"qr\":\"",stdout);
    for (size_t k=0;k<n;k+=3) {
        unsigned a=buf[k], b=k+1<n?buf[k+1]:0, c=k+2<n?buf[k+2]:0;
        putchar(b64[a>>2]); putchar(b64[(a&3)*16+(b>>4)]);
        putchar(k+1<n?b64[(b&15)*4+(c>>6)]:'='); putchar(k+2<n?b64[c&63]:'=');
    }
    puts("\"}");
    return 1;
}

/* Resolve only full-name homophones. It never mutates or chooses among ties.
 * Exact and contextual names are handled by the caller before this fallback. */
static int resolve_name(const char *target, const char *action, size_t n) {
    char wanted[256], spoken[256], capability[40];
    if (!n || n > OUTPUT_MAX || memchr(input, 0, n) ||
        strlen(target) >= NAME || wake_pinyin_phrase(target, wanted, sizeof wanted) < 3 ||
        strstr(target,"门禁") || strstr(target,"门锁") || strstr(target,"门铃") ||
        strstr(target,"闸") || strstr(target,"车库")) return 1;
    size_t len = strlen(target);
    if (len >= 3 && !strcmp(target+len-3,"门")) return 1;
    if (strcmp(action,"on") && strcmp(action,"off") && strcmp(action,"brightness") &&
        strcmp(action,"temperature") && strcmp(action,"mode") && strcmp(action,"light_mode") &&
        strcmp(action,"light_color") && strcmp(action,"query_status") &&
        strcmp(action,"query_temperature") && strcmp(action,"query_target_temperature")) return 1;
    snprintf(capability,sizeof capability,",%s,",action);
    char *row = strchr(input,'\n');
    if (!row || (size_t)(row-input) != sizeof("LX06-HOME-1")-1 || strncmp(input,"LX06-HOME-1",sizeof("LX06-HOME-1")-1)) return 1;
    const char *winner = NULL;
    for (++row; *row; ) {
        char *next = strchr(row,'\n');
        if (next) *next++ = 0;
        char *tab = strchr(row,'\t');
        if (!tab || (size_t)(tab-row)>=NAME) return 1;
        *tab = 0;
        size_t l = strlen(row);
        int same = wake_pinyin_phrase(row,spoken,sizeof spoken) >= 3 && !strcmp(wanted,spoken);
        int excluded = strstr(row,"门禁") || strstr(row,"门锁") || strstr(row,"门铃") ||
            strstr(row,"闸") || strstr(row,"车库") || (l>=3 && !strcmp(row+l-3,"门"));
        *tab = '\t';
        if (same && !excluded) {
            char *end = strchr(tab+1,'\t'), list[224];
            if (!end || (size_t)(end-tab)>=sizeof(list)-1) return 1;
            snprintf(list,sizeof list,",%.*s,",(int)(end-tab-1),tab+1);
            if (strstr(list,capability)) {
                if (winner) return 3;
                winner = row;
            }
        }
        if (!next) break;
        row = next;
    }
    return winner && puts(winner)>=0 ? 0 : 1;
}

int main(int argc,char **argv) {
    if (argc==4 && !strcmp(argv[1],"resolve-name")) {
        size_t n=fread(input,1,sizeof(input),stdin);
        return ferror(stdin) ? 1 : resolve_name(argv[2],argv[3],n);
    }
    if (argc!=2 || (strcmp(argv[1],"normalize") && strcmp(argv[1],"normalize-private") && strcmp(argv[1],"qr-location") &&
        strcmp(argv[1],"qr-session") && strcmp(argv[1],"qr-png"))) return 2;
    int private_mode=!strcmp(argv[1],"normalize-private");
    size_t n=fread(input,1,sizeof(input),stdin);
    if (strcmp(argv[1],"normalize") && !private_mode) {
        if (ferror(stdin) || n>32768) return 1;
        int ok=!strcmp(argv[1],"qr-png") ? qr_png(n) : qr_account(argv[1],n);
        return ok && fflush(stdout)!=EOF ? 0 : 1;
    }
    if (ferror(stdin) || n>INPUT_MAX || xz_json_parse(&doc,input,n) || !collect()) {
        fputs("Incomplete or invalid Xiaomi home inventory.\n",stderr);
        return 1;
    }
    puts("LX06-HOME-1");
    for (size_t i=0;i<entry_count;++i) {
        printf("%s\tnone\t-\t-\t%s",entries[i].name,entries[i].status);
        if (private_mode) printf("\t%s",entries[i].id);
        putchar('\n');
    }
    return fflush(stdout)==EOF ? 1 : 0;
}
