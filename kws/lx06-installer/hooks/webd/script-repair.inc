/* Only the keeper-owned log of this deployment is eligible. Never follow a
 * script's logfile= setting, which can point at another app or a shared log. */
static int repair_file(const char *name, char digest[65], char *version) {
  int d=app_trusted_dir(APPPERSIST,0755,0);
  if (d<0) return -1;
  int f=app_open_file(d,name,O_RDONLY);
  close(d);
  if (f<0) return -1;
  LX06_STATBUF st;
  int result=-1;
  unsigned char hash[SHA256_DIGEST_LENGTH], *raw=NULL;
  if (LX06_FSTAT(f,&st) || st.st_size<10 || st.st_size>524288) goto done;
  size_t size=(size_t)st.st_size;
  raw=malloc(size);
  if (!raw || read(f,raw,size)!=(ssize_t)size || !SHA256(raw,size,hash)) goto done;
  app_script_version(raw,size,version);
  if (!*version) goto done;
  for (size_t i=0;i<sizeof hash;i++) snprintf(digest+i*2,3,"%02x",hash[i]);
  result=0;
done:
  free(raw); close(f); return result;
}

static long repair_started(const char *name, int *logged) {
  char leaf[96], line[64]={0};
  int d=app_trusted_dir(APPDIR,0700,0);
  if (d<0) return 0;
  snprintf(leaf,sizeof leaf,".%s.used",name);
  int f=app_open_file(d,leaf,O_RDONLY);
  close(d);
  if (f<0) return 0;
  ssize_t n=read(f,line,sizeof line-1);
  close(f);
  long started=0;
  return n>0 && sscanf(line,"%ld %d",&started,logged)==2 ? started : 0;
}

static void repair_tail(const char *name, char *log, size_t limit) {
  char path[256];
  log_path_for(name,path,sizeof path);
  int f=app_log_open(path,O_RDONLY);
  if (f<0) return;
  off_t end=lseek(f,0,SEEK_END);
  off_t start=end>(off_t)limit ? end-(off_t)limit : 0;
  ssize_t n=end>0 && lseek(f,start,SEEK_SET)>=0 ? read(f,log,limit) : 0;
  close(f);
  if (n<=0) return;
  log[n]=0;
  /* Drop a clipped first line so a credential cannot lose its label. */
  if (start) {
    char *first=strchr(log,'\n');
    if (!first) {log[0]=0;return;}
    first++;
    memmove(log,first,strlen(first)+1);
  }
  for (char *p=log;*p;p++) if ((unsigned char)*p<32 && *p!='\n' && *p!='\t') *p=' ';
}

static int repair_lines_match(char *selected, const char *source) {
  for (char *line=selected; *line;) {
    char *end=strchr(line,'\n');
    if (end) *end=0;
    size_t len=strlen(line);
    while (*source) {
      size_t n=strcspn(source,"\n");
      if (len==n && !memcmp(line,source,n)) break;
      source+=n+(source[n]!=0);
    }
    if (!*source) return 0;
    source+=len+(source[len]!=0);
    if (!end) break;
    *end='\n'; line=end+1;
  }
  return 1;
}

/* Re-read the installed bytes and successful launch on submit. The browser
 * can omit lines but cannot attach another file or substitute app metadata. */
static int repair_request(int fd,const char *body,int preview,char *out,size_t cap) {
  char name[65],digest[65],version[LX06_SCRIPT_VERSION_MAX+1],entry[65];
  long installed=0;
  int logged=0;
  if (app_json_str(body,"filename",name,sizeof name) || !app_name_safe(name) ||
      repair_file(name,digest,version)) {
    app_http_error(fd,409,"no_publisher");return -1;
  }
  int count=appmeta_count();
  for (int i=0;i<count;i++) {
    long t=0;
    if (!appmeta_get(i,entry,sizeof entry,&t) && !strcmp(entry,name)) {installed=t;break;}
  }
  long used=repair_started(name,&logged);
  if (installed<=0 || used<installed) {app_http_error(fd,409,"not_used");return -1;}
  char tail[8193]={0},selected[4097]={0},description[2001]={0};
  if (logged) repair_tail(name,tail,preview?4096:8192);
  if (!preview) {
    char expect[65],stamp[64],actual[64];
    snprintf(actual,sizeof actual,"%ld-%ld",installed,used);
    if (app_json_str(body,"sha256",expect,sizeof expect) || strcmp(expect,digest) ||
        app_json_str(body,"stamp",stamp,sizeof stamp) || strcmp(stamp,actual) ||
        app_json_str(body,"log",selected,sizeof selected) || !repair_lines_match(selected,tail)) {
      app_http_error(fd,409,"repair_changed");return -1;
    }
    if (app_json_str(body,"description",description,sizeof description) || !*description) {
      app_http_error(fd,422,"repair_text");return -1;
    }
  }
  char escaped[8208],message[4016];
  const char *log=preview?tail:selected;
  json_escape(log,strlen(log),escaped,sizeof escaped);
  for (char *p=description;*p;p++) if ((unsigned char)*p<32 && *p!='\n' && *p!='\t') *p=' ';
  json_escape(description,strlen(description),message,sizeof message);
  int n=snprintf(out,cap,"{\"ok\":true,\"filename\":\"%s\",\"sha256\":\"%s\",\"version\":\"%s\","
      "\"installed\":%ld,\"used\":%ld,\"log\":\"%s\",\"description\":\"%s\"}",
      name,digest,version,installed,used,escaped,message);
  if (n<0 || (size_t)n>=cap) {app_http_error(fd,413,"repair_text");return -1;}
  return 0;
}
