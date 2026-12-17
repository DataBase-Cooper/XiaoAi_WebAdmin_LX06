#include <sys/mman.h>

static unsigned ww_model_bit(const char *word) {
  if (!*word) return 0;
  for (unsigned i=0;i<OWW_MODELS;i++)
    if (oww_head_slot(i) && !strcmp(word,oww_label(i))) return 1u<<i;
  return 0;
}

#define WW_MODEL_FULL "目前系统只支持最多8个唤醒词"

static unsigned ww_download_id(const char *word) {
  if (!strcmp(word,oww_pair_name(1))) return 1;
  if (!strcmp(word,oww_pair_name(2))) return 2;
  unsigned id=oww_head_id(word);
  return id>3?id:0;
}

static const unsigned char *ww_map_model(size_t *length) {
  int fd=open(OWW_PACK_FILE,O_RDONLY|O_CLOEXEC|O_NOFOLLOW|O_NONBLOCK);
  if(fd<0) return NULL;
  struct stat st;
  void *ptr=MAP_FAILED;
  if(!fstat(fd,&st) && oww_safe_file(&st) && oww_pack_size_ok(st.st_size))
    ptr=mmap(NULL,st.st_size,PROT_READ,MAP_PRIVATE,fd,0);
  close(fd);
  if(ptr==MAP_FAILED) return NULL;
  if(oww_digest_ok(ptr,st.st_size)){*length=st.st_size;return ptr;}
  munmap(ptr,st.st_size);
  return NULL;
}

static int ww_reuse_matches(const char *buf,size_t n,size_t size) {
  const char prefix[]="LX06-REUSE-";
  return oww_pack_size_ok(size) && n==sizeof(prefix)-1+64 && !memcmp(buf,prefix,sizeof(prefix)-1) &&
      !memcmp(buf+sizeof(prefix)-1,oww_expected_sha(size),64);
}

static void h_model_demo(int fd,const char *word) {
  unsigned bit=ww_model_bit(word);
  size_t size=0;
  if (!(oww_installed_mask()&bit)) {app_http_error(fd,404,"请先安装模型");return;}
  const unsigned char *pack=NULL,*audio=NULL;
  unsigned length=0;
  if (oww_head_at(__builtin_ctz(bit))) {
    const struct oww_head *model=oww_head_at(__builtin_ctz(bit));
    if (!model || model->id!=ww_download_id(word)){app_http_error(fd,409,"模型已变化");return;}
    audio=model->demo;
    length=model->demo_size;
  } else {
    pack=ww_map_model(&size);
    if (!pack){app_http_error(fd,404,"请先安装模型");return;}
    unsigned start=bit==1?OWW_XZ_START:OWW_GJ_START;
    if(size!=OWW_PACK_SIZE) start=bit==1?OWW_XZ_COMPACT_START:OWW_GJ_COMPACT_START;
    audio=pack+start;
    length=bit==1?OWW_XZ_SIZE:OWW_GJ_SIZE;
  }
  char head[180];
  int n=snprintf(head,sizeof head,"HTTP/1.1 200 OK\r\nContent-Type: audio/mpeg\r\nContent-Length: %u\r\n"
      "Cache-Control: private, no-store\r\nConnection: close\r\n\r\n",length);
  if(!write_all(fd,head,(size_t)n)) write_all(fd,audio,length);
  if(pack) munmap((void *)pack,size);
}

/* Serialized by the existing wake configuration lock. The selection is the commit point. */
static int ww_model_save(const char *path,const void *data,size_t n) {
  const char *tmp=OWW_MODEL_DIR "/.pair-next";
  unlink(tmp);
  int fd=open(tmp,O_CREAT|O_EXCL|O_WRONLY|O_CLOEXEC|O_NOFOLLOW,0600);
  if(fd<0) return -1;
  int rc=wake_log_write_all(fd,data,n) || fsync(fd);
  if(close(fd) || rc || rename(tmp,path)){unlink(tmp);return -1;}
  return 0;
}

/* An index may have belonged to a different word. Reset only the new word
 * before making it visible, using the existing DATA file layout. */
static int ww_model_strict_default(unsigned bit) {
  unsigned slot=__builtin_ctz(bit);
  unsigned first=slot>=OWW_ADDITIONAL_FIRST?OWW_ADDITIONAL_FIRST:0;
  unsigned limit=first?OWW_MODELS:OWW_CORE_MODELS;
  const char *route=first?OWW_ROUTE_DIR "/" OWW_ADDITIONAL_ROUTE_FILE:OWW_ROUTE_DIR "/" OWW_ROUTE_FILE;
  const char *level=first?OWW_ROUTE_DIR "/" OWW_ADDITIONAL_THRESHOLD_FILE:OWW_ROUTE_DIR "/" OWW_THRESHOLD_FILE;
  const char *path=first?OWW_ROUTE_DIR "/" OWW_ADDITIONAL_NEAR_FILE:OWW_ROUTE_DIR "/" OWW_NEAR_FILE;
  struct oww_routes routes;
  int thresholds[OWW_MODELS];
  oww_read_routes(&routes);
  oww_read_thresholds(thresholds);
  strcpy(routes.target[slot],"official");
  thresholds[slot]=60;
  char targets[OWW_MODELS*OWW_TARGET_SIZE],levels[OWW_MODELS*5];
  size_t t=0,l=0;
  for(unsigned i=first;i<limit;++i){
    t+=snprintf(targets+t,sizeof(targets)-t,"%s\n",routes.target[i]);
    l+=snprintf(levels+l,sizeof(levels)-l,"%d\n",thresholds[i]);
  }
  if(ww_model_save(route,targets,t) || ww_model_save(level,levels,l)) return -1;
  unsigned mask=oww_read_near_mask() & ~bit;
  char values[OWW_MODELS+1];
  for(unsigned i=first;i<limit;++i) values[i-first]=(mask&(1u<<i))?'1':'0';
  values[limit-first]='\n';
  return ww_model_save(path,values,limit-first+1);
}

/* When no shared encoder is present the response contains the head followed
 * by a known V2 pack. Resumed transfers are verified as a single object. */
static size_t ww_head_payload(const char *buf,size_t n,unsigned id,int with_base) {
  if(n<sizeof(struct oww_head)+32) return 0;
  const struct oww_head *h=(const struct oww_head *)buf;
  if(h->id!=id || h->demo_size>65536) return 0;
  size_t size=sizeof(*h)+h->demo_size+32;
  if(n!=size+(with_base?OWW_COMPACT_SIZE:0) || !oww_head_valid(h,size)) return 0;
  if(with_base && !oww_digest_ok(buf+size,OWW_COMPACT_SIZE)) return 0;
  return size;
}

/* Called under the market lock, only on an explicit inventory refresh.
 * Hash the entire verified .kw, not the payload covered by its trailer. */
static int ww_market_snapshot(char *dst,size_t cap,const char *body){
  size_t used=strlen(body);
  while(used && isspace((unsigned char)body[used-1]))used--;
  if(!used || body[used-1]!='}' || used+20>=cap)return 0;
  memcpy(dst,body,--used);
  used+=snprintf(dst+used,cap-used,",\"installed\":{");
  unsigned mask=oww_installed_mask(),count=0;
  for(unsigned i=0;i<OWW_MODELS;i++){
    if(!(mask&(1u<<i)))continue;
    const struct oww_head *h=oww_head_at(i);
    char sha[65]="legacy";
    if(h){
      unsigned char hash[32];
      if(!SHA256((const unsigned char *)h,oww_heads[i].st.st_size,hash))return 0;
      for(unsigned j=0;j<32;j++)snprintf(sha+j*2,3,"%02x",hash[j]);
    }else if(!oww_pair_id(i))return 0;
    const char *label=oww_label(i);
    int n=snprintf(dst+used,cap-used,"%s\"%s\":\"%s\"",count++?",":"",label,sha);
    if(n<0 || (size_t)n+3>cap-used)return 0;
    used+=n;
  }
  memcpy(dst+used,"}}",3);
  return 1;
}

static int ww_version_matches(const char *buf,size_t head_size,const char *version){
  if(!*version)return 1;
  unsigned char digest[32];
  const char *hex="0123456789abcdef";
  if(!head_size || !SHA256((const unsigned char *)buf,head_size,digest))return 0;
  for(int i=0;i<32;i++)
    if(version[2*i]!=hex[digest[i]>>4] || version[2*i+1]!=hex[digest[i]&15])return 0;
  return 1;
}

static void ww_model_change(int fd,const char *word,const char *buf,size_t n) {
  struct stat st;
  int lock=open("/tmp/lx06-ww-mutate.lock",O_RDWR|O_CREAT|O_CLOEXEC|O_NOFOLLOW,0600);
  if(lock<0 || flock(lock,LOCK_EX|LOCK_NB)){app_http_error(fd,409,"唤醒配置忙，请重试");return;}
  if((mkdir(OWW_MODEL_DIR,0755) && errno!=EEXIST) || lstat(OWW_MODEL_DIR,&st) ||
      !S_ISDIR(st.st_mode) || st.st_uid!=geteuid() || (st.st_mode&0022)) {
    app_http_error(fd,507,"模型目录不可用");return;
  }
  unsigned id=ww_download_id(word),bit=ww_model_bit(word),old=oww_selected_mask();
  unsigned stored=oww_stored_mask();
  int fresh=!(stored&bit);
  if (!buf && fresh){app_http_error(fd,409,"该模型已卸载");return;}
  if (bit&OWW_PAIR_MASK) {
    if (!buf && !oww_head_at(__builtin_ctz(bit))) id=0;
  }
  if(!bit && id && buf){
    unsigned available=OWW_HEAD_MASK & ~stored;
    if(available) bit=1u<<__builtin_ctz(available);
  }
  if(!bit){app_http_error(fd,409,buf?WW_MODEL_FULL:"该模型已卸载");return;}
  char path[128];
  if(id) oww_head_path(path,__builtin_ctz(bit));
  /* If an interrupted legacy migration left both markers, the private head wins. */
  if(id && (old&bit) && oww_head_at(__builtin_ctz(bit))){
    old&=~bit;
    if(ww_model_save(OWW_SELECTION,&old,sizeof old)){app_http_error(fd,507,"无法保存模型选择");return;}
  }
  if(buf){
    size_t size=0,head_size=0;
    const unsigned char *mapped=ww_map_model(&size);
    if(mapped) munmap((void*)mapped,size);
    if(id) {
      head_size=ww_head_payload(buf,n,id,!size);
      if(!head_size || !oww_slot_matches(__builtin_ctz(bit),(const struct oww_head *)buf)){app_http_error(fd,502,"模型校验失败，请重新下载");return;}
    }else if(!ww_reuse_matches(buf,n,size) && !oww_digest_ok(buf,n)){
      app_http_error(fd,502,"模型校验失败，请重新下载");return;
    }
    if(!size || id){
      long total,used,avail;
      if(fs_space_kb(OWW_MODEL_DIR,&total,&used,&avail) || avail<(long)((n+1023)/1024)+512){
        app_http_error(fd,507,"DATA 空间不足，请先腾出空间");return;
      }
    }
    if((id?fresh:!(old&bit)) && ww_model_strict_default(bit)){
      app_http_error(fd,507,"无法初始化唤醒配置");return;
    }
    if(!size && ww_model_save(OWW_PACK_FILE,buf+head_size,n-head_size)){
      app_http_error(fd,507,"模型写入失败");return;
    }
    unsigned next=old|bit;
    if(id?ww_model_save(path,buf,head_size):ww_model_save(OWW_SELECTION,&next,sizeof next)){
      if(!size && !old && !(oww_installed_mask()&OWW_HEAD_MASK)) unlink(OWW_PACK_FILE);
      app_http_error(fd,507,"无法保存模型选择");return;
    }
    if(id && (old&bit)){
      /* Commit the replacement before retiring only this legacy pack bit. */
      next=old&~bit;
      if(ww_model_save(OWW_SELECTION,&next,sizeof next)){
        unlink(path);
        app_http_error(fd,507,"无法保存模型选择");return;
      }
    }
  }else{
    unsigned next=old&~bit;
    if(id ? unlink(path) : (next ? ww_model_save(OWW_SELECTION,&next,sizeof next) :
        (unlink(OWW_SELECTION) && errno!=ENOENT))){
      app_http_error(fd,507,"卸载失败，请重试");return;
    }
    if(!next && !(oww_installed_mask()&~bit) && unlink(OWW_PACK_FILE) && errno!=ENOENT){
      app_http_error(fd,507,"共享模型清理失败");return;
    }
  }
  char pending[128];
  oww_warm_clear(__builtin_ctz(bit));
  if (!buf || fresh) {
    snprintf(pending,sizeof pending,"/data/lx06/warm-owner-%s",word);
    unlink(pending);
  }
  int dir=open(OWW_MODEL_DIR,O_DIRECTORY|O_RDONLY|O_NOFOLLOW|O_CLOEXEC);
  if(dir>=0){fsync(dir);close(dir);}
  close(lock);
  h_oww_status(fd);
}
