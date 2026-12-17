/* Web88 only. A query returns four editable rows. Changes apply to that exact
 * page, never to the whole collection. No UI field can dispatch an action. */
#include "../doubao/src/json.c"
#define PAGE_SIZE 4
#define ROW_LIMIT (PAGE_SIZE+1)
struct entry {
    char id[33], key[MAX_KEY+1], value[MAX_VAL+1];
};
struct view {
    struct entry items[ROW_LIMIT];
    char query[MAX_KEY+1], cursor[161];
    int rules,page,total,count;
};
struct prefs { int enabled,details; };
static int problem(const char *message) {
    printf("{\"message\":\"%s\"}\n",message);
    return 1; /* An open transaction rolls back on close. */
}
static void quoted(const char *s) {
    putchar('"');
    for(;*s;s++){
        if(*s=='"' || *s=='\\')putchar('\\');
        putchar(*s);
    }
    putchar('"');
}
static int valid_text(const char *s,size_t n){
    if(!clean(s,n))return 0;
    for(;*s;s++)if((unsigned char)*s<32||*s==127)return 0;
    return 1;
}
static int same(const struct entry *a,const struct entry *b){
    return equal(a->key,b->key)&&equal(a->value,b->value);
}
/* Optimistic edit check, not an authentication mechanism. */
static uint64_t mix(uint64_t h,const char *s){
    do { h=(h^(unsigned char)*s)*1099511628211ULL; }while(*s++);
    return h;
}
static void fetch(struct view *v,struct prefs p){
    const char *where=" WHERE (?1='' OR instr(lower(k),lower(?1)) OR instr(lower(v),lower(?1)))";
    const char *table=v->rules?"rule":"fact";
    char query[256];
    snprintf(query,sizeof query,"SELECT count(*) FROM %s%s",table,where);
    sqlite3_stmt *s=stmt(query);txt(s,1,v->query);
    if(!row(s))fail();
    v->total=sqlite3_column_int(s,0);
    sqlite3_finalize(s);
    int last=v->total?(v->total-1)/PAGE_SIZE:0;
    if(v->page>last)v->page=last;
    if(v->page<0)v->page=0;
    snprintf(query,sizeof query,"SELECT k,v FROM %s%s ORDER BY %s LIMIT ?2 OFFSET ?3",table,where,v->rules?"k":"id DESC");
    s=stmt(query);
    txt(s,1,v->query);num(s,2,PAGE_SIZE);num(s,3,v->page*PAGE_SIZE);
    uint64_t digest=mix(14695981039346656037ULL,v->query);
    v->count=0;
    while(row(s)){
        struct entry *e=&v->items[v->count++];
        snprintf(e->key,sizeof e->key,"%s",col(s,0));
        snprintf(e->value,sizeof e->value,"%s",col(s,1));
        digest=mix(mix(digest,e->key),e->value);
    }
    sqlite3_finalize(s);
    for(int i=0;i<v->count;i++)
        snprintf(v->items[i].id,sizeof v->items[i].id,"item_%016llx_%d",(unsigned long long)digest,i);
    snprintf(v->cursor,sizeof v->cursor,"%d:%d:%d%d:%016llx:%s",v->rules,v->page,p.enabled,p.details,(unsigned long long)digest,v->query);
}
static void display(struct view *v,struct prefs p,const char *msg){
    const char *kind=v->rules?"家居口令":"普通记忆";
    int pages=v->total?(v->total+PAGE_SIZE-1)/PAGE_SIZE:1;
    printf("{\"message\":\"%s%s · 共 %d 条 · 第 %d/%d 页\",",msg,kind,v->total,v->page+1,pages);
    printf("\"values\":{\"erase\":\"false\",\"has_rows\":\"%s\",",v->count?"yes":"no");
    printf("\"allow_home\":\"%s\",\"speak_details\":\"%s\",\"mode\":\"%s\",\"approve\":\"false\",\"cursor\":",
           p.enabled?"true":"false",p.details?"true":"false",v->rules?"rule":"fact");
    quoted(v->cursor);
    printf(",\"keyword\":");quoted(v->query);
    char data[2049]="[";size_t len=1;
    for(int i=0;i<v->count;i++){
        const struct entry *e=&v->items[i];
        int n=snprintf(data+len,sizeof(data)-len,"%s{\"id\":\"%s\",\"fields\":{\"key\":\"%s\",\"value\":\"%s\"}}",
                       i?",":"",e->id,e->key,e->value);
        if(n<=0 || (size_t)n+2>sizeof(data)-len)fail();
        len+=n;
    }
    strcpy(data+len,"]");
    printf(",\"entries\":");quoted(data);
    puts("}}");
}
static int parse_entries(const char *data,struct entry *items){
    xz_json_doc doc;
    char wrapped[2060];
    snprintf(wrapped,sizeof wrapped,"{\"rows\":%s}",data);
    if(xz_json_parse(&doc,wrapped,strlen(wrapped)))return -1;
    int array=xz_json_object_get(&doc,doc.root,"rows");
    if(array<0||doc.tokens[array].type!=XZ_JSON_ARRAY)return -1;
    int count=0;
    for(int t=doc.tokens[array].first_child;t>=0;t=doc.tokens[t].next_sibling){
        if(count>=ROW_LIMIT)return -1;
        int f=xz_json_object_get(&doc,t,"fields");
        struct entry *e=&items[count];
        if(f<0||xz_json_get_string(&doc,t,"id",e->id,sizeof e->id)||
           xz_json_get_string(&doc,f,"key",e->key,sizeof e->key)||
           xz_json_get_string(&doc,f,"value",e->value,sizeof e->value)||
           !valid_text(e->key,MAX_KEY)||!valid_text(e->value,MAX_VAL))return -1;
        for(int j=0;j<count;j++)if(equal(e->id,items[j].id)||equal(e->key,items[j].key))return -1;
        count++;
    }
    return count;
}
static int flag(const xz_json_doc *doc,int fields,const char *name){
    char buf[8];
    if(xz_json_get_string(doc,fields,name,buf,sizeof buf))return -1;
    return equal(buf,"true")?1:equal(buf,"false")?0:-1;
}
static int update_page(struct view *v,struct entry *items,int count,int approve,int save_changes){
    int keep[PAGE_SIZE]={0},write[ROW_LIMIT]={0},changed=count!=v->count;
    for(int i=0;i<count;i++){
        struct entry *e=&items[i];
        int j=0;
        while(j<v->count&&!equal(v->items[j].id,e->id))j++;
        if(j==v->count&&!prefix(e->id,"row_"))return problem("列表编号无效，请关闭后重新打开。");
        if(j<v->count&&same(e,&v->items[j])){keep[j]=1;continue;}
        changed=1;write[i]=1;
        if(v->rules){
            if(!valid_rule(e->key,e->value))
                return problem("口令或动作不支持。请填写完整动作，例如帮我冲一下厕所。");
            if(!approve&&save_changes)return problem("请勾选确认新增或修改家居口令。");
        }else if(!valid_fact(e->key,e->value))return problem("请勿保存密码、验证码或银行卡等敏感资料。");
    }
    if(!changed)return 0;
    if(!save_changes)return problem("列表尚未保存，请先保存更改再查询或翻页。");
    for(int j=0;j<v->count;j++)if(!keep[j]){
        sqlite3_stmt *q=stmt(v->rules?"DELETE FROM rule WHERE k=?":"DELETE FROM fact WHERE k=?");
        txt(q,1,v->items[j].key);done(q);
    }
    for(int i=0;i<count;i++)if(write[i]){
        struct entry *e=&items[i];
        char existing[MAX_VAL+1];
        if(exact(e->key,existing,0)||exact(e->key,existing,1))
            return problem("名称或口令已存在，请查询原记录后修改。");
        if(v->rules){
            sqlite3_stmt *q=stmt("INSERT INTO rule VALUES(?,?)");
            txt(q,1,e->key);txt(q,2,e->value);done(q);
        }else{
            if(integer("PRAGMA page_count")-integer("PRAGMA freelist_count")>=464)
                return problem("记忆空间不足，请先删除旧资料。");
            save(e->key,e->value);
        }
    }
    if(v->rules)for(int j=0;j<v->count+count;j++){
        sqlite3_stmt *q=stmt("DELETE FROM draft WHERE k=?");
        txt(q,1,j<v->count?v->items[j].key:items[j-v->count].key);done(q);
    }
    return 0;
}
/* Send only switches and empty transport fields to the existing settings
 * writer. No search text, private entries or revision is persisted there. */
static int set_prefs(struct prefs p){
    FILE *f=popen("/usr/lib/lx06/script-settings save /data/lx06/apps/memory_mcp.sh >/dev/null","w");
    if(!f)return 0;
    int n=fprintf(f,"{\"name\":\"memory_mcp.sh\",\"action\":\"save\",\"values\":{\"entries\":\"[]\",\"cursor\":\"\",\"keyword\":\"\",\"erase\":\"false\",\"approve\":\"false\",\"allow_home\":\"%s\",\"speak_details\":\"%s\"}}",p.enabled?"true":"false",p.details?"true":"false");
    return pclose(f)==0&&n>0;
}
static int manage(const char *action,struct prefs p){
    struct view view={0};
    const char *notice="";
    int saving=equal(action,"save");
    if(saving)begin();else sql("BEGIN");
    if(!equal(action,"load")){
        char input[16386],entries[2049],cursor[161],keyword[MAX_KEY+1];
        size_t n=fread(input,1,sizeof(input)-1,stdin);
        xz_json_doc doc;
        if(n>16384||xz_json_parse(&doc,input,n))return problem("请求格式错误。");
        int f=xz_json_object_get(&doc,doc.root,"values");
        if(f<0||xz_json_get_string(&doc,f,"entries",entries,sizeof entries)||
           xz_json_get_string(&doc,f,"cursor",cursor,sizeof cursor)||
           xz_json_get_string(&doc,f,"keyword",keyword,sizeof keyword)||
           (*keyword&&!valid_text(keyword,MAX_KEY)))return problem("请检查查询内容和列表。");
        int offset=0;
        if(sscanf(cursor,"%1d:%6d:%*2[01]:%*16[0-9a-f]:%n",&view.rules,&view.page,&offset)!=2||
           !offset||view.rules>1||strlen(cursor+offset)>MAX_KEY)
            return problem("请关闭后重新打开配置。");
        strcpy(view.query,cursor+offset);
        fetch(&view,p);
        if(!equal(view.cursor,cursor))return problem("记忆或设置已变化。请关闭后重新打开，未覆盖新内容。");
        struct entry items[ROW_LIMIT]={0};
        int count=parse_entries(entries,items);
        if(count<0)return problem("请检查重复名称、特殊字符及内容长度。");
        if(saving&&!count&&view.count&&flag(&doc,f,"erase")!=1)
            return problem("请勾选确认删除本页全部原记录。");
        if(update_page(&view,items,count,flag(&doc,f,"approve")==1,saving))return 1;
        if(saving){
            struct prefs next={flag(&doc,f,"allow_home"),flag(&doc,f,"speak_details")};
            if(next.enabled<0||next.details<0)return problem("缺少开关设置。");
            if((p.enabled!=next.enabled||p.details!=next.details)&&!set_prefs(next))
                return problem("设置保存失败，本次列表修改未提交。");
            p=next;notice="已保存。";
        }else if(equal(action,"find")||equal(action,"rules")){
            view.rules=equal(action,"rules");view.page=0;
        }else if(equal(action,"prev")||equal(action,"next")){
            view.page=!equal(keyword,view.query)?0:view.page+(equal(action,"next")?1:-1);
        }else return problem("未知操作。");
        strcpy(view.query,keyword);
    }
    fetch(&view,p);
    sql("COMMIT");
    display(&view,p,notice);
    return 0;
}
