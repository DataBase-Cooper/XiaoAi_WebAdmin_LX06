/* Market submissions revalidate binding before capture and before upload. */
#define WW_TRAIN_JOB "/tmp/lx06-training-job"
#define WW_TRAIN_ID WW_TRAIN_JOB "/id"
#define WW_TRAIN_STATE WW_TRAIN_JOB "/state"
#define WW_TRAIN_NEXT WW_TRAIN_JOB "/next"
#define WW_TRAIN_CANCEL WW_TRAIN_JOB "/cancel"
#define WW_TRAIN_WAV WW_TRAIN_JOB "/review.wav"
#define WW_TRAIN_CONFIRM WW_TRAIN_JOB "/confirm"
#ifndef WW_REVIEW_TICKS
#define WW_REVIEW_TICKS 600 /* 2 minutes at 200 ms */
#endif
/* The HTTP loop owns this state. The recorder holds the job lock until
 * it unlinks the file. Never accept a recording ID from another session. */
static char ww_review_session[128];
static unsigned ww_review_duration_ms, ww_review_elapsed_ms;
static int ww_review_completed;

/* Market titles consist of 2-16 CJK letters or ASCII letters/digits.
 * Whitespace separates words in names like "Hey Siri". */
static int ww_prompt_valid(const char *title) {
  const unsigned char *p=(const unsigned char *)title;
  int count=0, letter=0;
  while (p && *p) {
    if (*p==' ') { ++p; continue; }
    if (++count>16) return 0;
    if (*p>='0' && *p<='9') { ++p; continue; }
    letter=1;
    if ((*p>='a' && *p<='z') || (*p>='A' && *p<='Z')) { ++p; continue; }
    if (*p<0xe3 || *p>0xe9 || (p[1]&192)!=128 || (p[2]&192)!=128) return 0;
    unsigned c=((*p&15)<<12)|((p[1]&63)<<6)|(p[2]&63);
    if (c<0x3400 || (c>0x4dbf && c<0x4e00) || c>0x9fff) return 0;
    p+=3;
  }
  return count>=2 && letter;
}
#define WW_TRAIN_DECISION WW_TRAIN_JOB "/decision"

static int ww_train_id_valid(const char *id) {
  return id && strlen(id) == 32 && strspn(id, "0123456789abcdef") == 32;
}

static int ww_train_read(const char *path, char *out, size_t capacity) {
  int file = open(path, O_RDONLY | O_CLOEXEC | O_NOFOLLOW);
  if (file < 0) return -1;
  ssize_t n = read(file, out, capacity - 1);
  close(file);
  if (n < 1) return -1;
  out[n] = 0;
  return 0;
}

static int ww_train_write(const char *path, const char *value) {
  int file = open(path, O_WRONLY | O_TRUNC | O_CREAT | O_CLOEXEC | O_NOFOLLOW, 0600);
  if (file < 0) return -1;
  int failed = wake_log_write_all(file, value, strlen(value));
  if (close(file) || failed) return -1;
  return 0;
}

static void ww_train_state(const char *value) {
  if (!ww_train_write(WW_TRAIN_NEXT, value)) (void)rename(WW_TRAIN_NEXT, WW_TRAIN_STATE);
}

/* One short-lived guard per browser playback. The recorder can still
 * expire independently. A lost stop request must never leave KWS off. */
#include <poll.h>
#include <sys/socket.h>
static int ww_play_socket = -1;
static unsigned ww_play_seq;
static char ww_rejected_play[33];

static void ww_play_release(void) {
  ww_rejected_play[0]=0;
  if (ww_play_socket < 0) return;
  shutdown(ww_play_socket, SHUT_RDWR);
  close(ww_play_socket);
  ww_play_socket = -1;
}

static int ww_play_kws(const char *state) {
  return ww_sample_worker("exec /usr/bin/timeout -t 2 /usr/lib/lx06/xiaoai/xiaoai-ctl kws \"$1\"",
                          state, "", "", "");
}

static void ww_play_guard(int fd, int control) {
  struct pollfd stop = { .fd = control, .events = POLLIN };
  int lease = -1;
  /* A quick replay may overlap the previous guard's audio drain. */
  for (int i = 0; i < 30; ++i) {
    lease = lx06_session_take_idle();
    if (lease >= 0 || errno != EWOULDBLOCK || poll(&stop, 1, 20)) break;
  }
  int gate = open("/tmp/lx06-kws-gate.lock", O_RDWR|O_CREAT|O_CLOEXEC|O_NOFOLLOW, 0600);
  if (lease < 0 || gate < 0 || flock(gate, LOCK_EX|LOCK_NB) ||
      lx06_idle_epoch_changed(lease) || poll(&stop, 1, 0) ||
      (!ww_rejected_play[0] && !access(WW_TRAIN_DECISION, F_OK)) || !access("/tmp/mipns/mute", F_OK)) {
    app_http_error(fd, 409, "音箱忙或已静音，请稍后再试听");
    return;
  }
  if (ww_play_kws("off") || poll(&stop, 1, 0)) {
    app_http_error(fd, 503, "未能暂停唤醒，请重新试听");
  } else {
    /* Only a successful guard starts the review clock in the parent.
     * A denied, interrupted or timed-out play cannot unlock submission. */
    int64_t began=lk_now_ms();
    if (!ww_rejected_play[0] &&
        send(control,&began,sizeof began,MSG_NOSIGNAL)!=(ssize_t)sizeof began) {
      app_http_error(fd,409,"试听请求已过期");
    } else {
      send_json(fd, "{\"ok\":true,\"state\":\"protected\"}");
      close(fd);
      /* The WAV is at most 4 seconds. Keep the lease through output drain. */
      (void)poll(&stop, 1, 8000);
      usleep(250000);
    }
  }
  if (ww_play_kws("on") && ww_play_kws("on")) ww_kws_gate(1);
}

static void ww_play_start(int fd) {
  int pair[2];
  if (socketpair(AF_UNIX, SOCK_STREAM|SOCK_CLOEXEC, 0, pair) == 0) {
    pid_t child = fork();
    if (!child) {
      signal(SIGCHLD, SIG_DFL);
      ww_sample_close_fds(fd, pair[1], -1);
      ww_play_guard(fd, pair[1]);
      _exit(0);
    }
    close(pair[1]);
    if (child > 0) { ww_play_socket = pair[0]; return; }
    close(pair[0]);
  }
  app_http_error(fd, 503, "试听暂不可用");
}

static int ww_train_review(const char *word) {
  if (!access(WW_TRAIN_CANCEL,F_OK)) return 22;
  ww_train_state("review");
  for (int tick=0; tick<WW_REVIEW_TICKS; ++tick) {
    if (!access(WW_TRAIN_CANCEL,F_OK)) return 22;
    if (!access("/tmp/mipns/mute",F_OK)) return 23;
    if (!access(WW_TRAIN_CONFIRM,F_OK)) {
      ww_train_state("uploading");
      /* The sample worker rechecks the current Xiaomi binding against
       * the account that authorized this recording. No implicit retry. */
      int code = ww_sample_worker(ww_market_script,"sample",word,WW_TRAIN_WAV,"");
      if (code != 14 && code != 13 && code != 20 && code != 32) return code;
      /* Consume this attempt before unlocking the next explicit decision.
       * Keep the reviewed WAV and original account under the same job lock. */
      if (unlink(WW_TRAIN_CONFIRM) || rmdir(WW_TRAIN_DECISION)) return 20;
      ww_train_state(code == 32 ? "retry_xiaomi" : "retry");
      tick = 0;
    }
    usleep(200000);
  }
  return 29;
}

/* Retire outstanding wake tickets and keep paired detection out of this
 * capture. Enrollment has its own processed PCM subscriber. */
static int ww_train_capture(const char *raw_name, const char *word, const char *title) {
  int lease = -1;
  for (int attempt = 0; attempt < 10; ++attempt) {
    lease = lx06_session_take_idle();
    if (lease >= 0) break;
    if (errno != EWOULDBLOCK || lx06_session_busy()) return 13;
    usleep(2000);
  }
  if (lease < 0) return 13;
  int code = 20;
  if (!lx06_idle_epoch_changed(lease)) {
    code = ww_sample_worker(ww_training_script, raw_name, word, title, "");
    /* Recover if the recorder died before its EXIT handler ran. */
    if (code == 20) ww_kws_gate(1);
  }
  close(lease);
  return code;
}

static int ww_train_record(const char *word, const char *title) {
  int code = ww_sample_worker(ww_market_script, "check", word, "", "");
  if (code) return code;
  if (!access(WW_TRAIN_CANCEL, F_OK)) return 22;

  char raw_name[] = "/tmp/lx06-training-raw.XXXXXX";
  int raw = mkstemp(raw_name);
  if (raw < 0) return 20;
  code = ww_train_capture(raw_name, word, title);
  unlink(raw_name);
  unsigned char *pcm = NULL;
  size_t bytes = 0;
  if (!code) {
    pcm = malloc(128000);
    ssize_t n = pcm ? pread(raw, pcm, 128000, 0) : -1;
    if (n < 32000 || (n & 1)) code = 21;
    else {
      bytes = (size_t)n;
      unsigned voiced = 0;
      /* Keep the full pre-roll for the first syllable. A residual cue
       * alone must not qualify as speech. Skip the first 500 ms only
       * for this energy check, never when saving the audio. */
      const size_t cue_tail_bytes = 500u * 32u;
      for (size_t i = cue_tail_bytes; i < bytes; i += 2) {
        int sample = (int16_t)((unsigned)pcm[i] | (unsigned)pcm[i + 1] << 8);
        if (sample > 320 || sample < -320) ++voiced;
      }
      if (voiced < 160) code = 21;
    }
  }
  close(raw);
  if (!code) {
    int output = open(WW_TRAIN_WAV,O_WRONLY|O_CREAT|O_EXCL|O_CLOEXEC|O_NOFOLLOW,0600);
    if (output < 0) code = 20;
    else {
      unsigned char wav[44];
      ww_log_wav_header(wav, (uint32_t)bytes);
      int failed = wake_log_write_all(output, wav, sizeof wav) || wake_log_write_all(output, pcm, bytes);
      if (close(output) || failed) code = 20;
    }
  }
  free(pcm);
  if (!code) code = ww_train_review(word);
  unlink(WW_TRAIN_WAV);
  if (!access(WW_TRAIN_CANCEL, F_OK)) return 22;
  return code;
}

static void h_oww_training_sample(int fd, const char *query, const char *cookie, const char *title) {
  char token[128];
  if (sess_token_from_cookie(cookie, token, sizeof token)) {
    app_http_error(fd,403,"请重新登录");return;
  }
  char word[12]={0};
  const char *id=NULL;
  if (query && !strncmp(query,"model=",6)) {
    const char *end=strstr(query+6,"&id=");
    if (end && end>query+6 && end-(query+6)<=9 && query[6]!='0' &&
        strspn(query+6,"0123456789")== (size_t)(end-query-6)) {
      memcpy(word,query+6,(size_t)(end-query-6));
      id=end+4;
    }
  }
  if (!ww_train_id_valid(id) || !ww_prompt_valid(title)) { app_http_error(fd,400,"录音请求无效"); return; }
  if (!access("/tmp/mipns/mute",F_OK)) {app_http_error(fd,409,"请先解除音箱静音"); return;}
  if(mkdir(WW_TRAIN_JOB,0700) && errno!=EEXIST){
    app_http_error(fd,503,"录音暂不可用");return;
  }
  int dir=open(WW_TRAIN_JOB,O_DIRECTORY|O_CLOEXEC|O_NOFOLLOW|O_RDONLY);
  if(dir<0 || !wake_log_private(dir,S_IFDIR,NULL)){
    if(dir>=0)close(dir);
    app_http_error(fd,503,"录音目录异常");return;
  }
  int guard=openat(dir,"lock",O_RDWR|O_CREAT|O_CLOEXEC|O_NOFOLLOW,0600);
  close(dir);
  if (guard < 0 || flock(guard, LOCK_EX | LOCK_NB)) {
    if (guard >= 0) close(guard);
    app_http_error(fd, 429, "已有录音正在进行");
    return;
  }
  strcpy(ww_review_session,token);
  ww_review_elapsed_ms=ww_review_duration_ms=0;
  ww_review_completed=0;
  ww_play_release();
  ww_play_seq=0;
  unlink(WW_TRAIN_WAV);
  unlink(WW_TRAIN_CONFIRM);
  unlink(WW_TRAIN_JOB "/account");
  unlink(WW_TRAIN_CANCEL);
  rmdir(WW_TRAIN_DECISION);
  unlink(WW_TRAIN_STATE);
  if (ww_train_write(WW_TRAIN_ID, id)) {
    close(guard);
    app_http_error(fd, 503, "录音暂不可用");
    return;
  }
  ww_train_state("verifying");
  pid_t worker = fork();
  if (!worker) {
    signal(SIGCHLD, SIG_DFL);
    ww_sample_close_fds(guard, -1, -1);
    int code = ww_train_record(word, title);
    unlink(WW_TRAIN_JOB "/account");
    char result[16];
    snprintf(result, sizeof result, "%d", code);
    ww_train_state(result);
    close(guard);
    _exit(0);
  }
  close(guard);
  if (worker < 0) {
    ww_train_state("20");
    app_http_error(fd, 503, "录音暂不可用");
    return;
  }
  send_json(fd, "{\"ok\":true,\"state\":\"verifying\"}");
}

enum ww_train_action { WW_STATUS, WW_CANCEL, WW_LISTEN, WW_PLAY, WW_STOP, WW_FINISH, WW_SUBMIT };
static void h_oww_training_state(int fd, const char *query, const char *cookie, enum ww_train_action action) {
  char token[128];
  if (sess_token_from_cookie(cookie,token,sizeof token) || strcmp(token,ww_review_session)) {
    app_http_error(fd,404,"录音已结束或不存在");return;
  }
  const char *id = query && !strncmp(query, "id=", 3) ? query + 3 : NULL;
  char active[34], status[18], job[33];
  unsigned seq = 0;
  if (action==WW_PLAY || action==WW_STOP || action==WW_FINISH) {
    if (!id || strlen(id)<38 || strncmp(id+32,"&seq=",5) || strlen(id+37)>9 ||
        strspn(id+37,"0123456789")!=strlen(id+37) || !(seq=atoi(id+37))) {
      app_http_error(fd,400,"试听请求无效");return;
    }
    memcpy(job,id,32);job[32]=0;id=job;
  }
  if (!ww_train_id_valid(id) || ww_train_read(WW_TRAIN_ID, active, sizeof active) || strcmp(id, active) ||
      ww_train_read(WW_TRAIN_STATE, status, sizeof status)) {
    app_http_error(fd, 404, "录音已结束或不存在");
    return;
  }
  int review = !strcmp(status,"review");
  int can_submit = review || !strcmp(status,"retry") || !strcmp(status,"retry_xiaomi");
  int can_cancel = can_submit || !strcmp(status,"recording") || !strcmp(status,"verifying");
  /* Ignore a delayed stop from an earlier pause or replay. A stop may
   * also arrive before its matching start after a network timeout. */
  if (action==WW_STOP || action==WW_FINISH) {
    int finish=action==WW_FINISH, valid=0;
    if (!ww_rejected_play[0] && seq==ww_play_seq && ww_play_socket>=0) {
      int64_t began;
      if (review && ww_review_duration_ms && access(WW_TRAIN_DECISION,F_OK) &&
          access("/tmp/mipns/mute",F_OK) &&
          recv(ww_play_socket,&began,sizeof began,MSG_DONTWAIT)==(ssize_t)sizeof began) {
        int64_t elapsed=lk_now_ms()-began;
        if (elapsed>=0 && elapsed<8000) {
          valid=1;
          if (ww_review_elapsed_ms<ww_review_duration_ms)
            ww_review_elapsed_ms+=(unsigned)elapsed;
        }
      }
      ww_play_release();
    } else if (!finish && !ww_rejected_play[0] && seq>ww_play_seq) {
      ww_play_seq=seq;ww_play_release();
    }
    if (finish) {
      if (!valid || ww_review_elapsed_ms<ww_review_duration_ms) {
        app_http_error(fd,409,"请完整试听本次录音");return;
      }
      ww_review_completed=1;
    }
    send_json(fd,"{\"ok\":true}");return;
  }
  if (action==WW_LISTEN || action==WW_PLAY || action==WW_SUBMIT) {
    if (!(action==WW_SUBMIT ? can_submit : review) || !access(WW_TRAIN_DECISION,F_OK) ||
        !access("/tmp/mipns/mute",F_OK)) {
      app_http_error(fd,409,"当前录音不可用，请重新录制");return;
    }
    if (action==WW_LISTEN) {
      int audio=open(WW_TRAIN_WAV,O_RDONLY|O_CLOEXEC|O_NOFOLLOW);
      struct stat st;
      if (audio<0 || fstat(audio,&st) || !S_ISREG(st.st_mode) ||
          st.st_size<32044 || st.st_size>128044) {
        if (audio>=0) close(audio);
        app_http_error(fd,404,"录音已过期，请重新录制");return;
      }
      char head[192];
      int len=snprintf(head,sizeof head,"HTTP/1.1 200 OK\r\nContent-Type: audio/wav\r\nContent-Length: %lu\r\n"
          "Cache-Control: private, no-store\r\nConnection: close\r\n\r\n",(unsigned long)st.st_size);
      if (len>0 && (size_t)len<sizeof head && !write_all(fd,head,(size_t)len) &&
          !ww_log_copy_pcm(fd,audio,(unsigned)st.st_size))
        ww_review_duration_ms=(unsigned)(st.st_size-44+31)/32;
      close(audio);return;
    }
    if (!ww_review_duration_ms) {app_http_error(fd,409,"请先试听本次录音");return;}
    if (action==WW_PLAY) {
      if (seq<=ww_play_seq) {app_http_error(fd,409,"试听请求已过期");return;}
      ww_play_seq=seq;
      ww_play_release();
      ww_play_start(fd);return;
    }
    if (!ww_review_completed || ww_play_socket>=0) {
      app_http_error(fd,409,"请完整试听本次录音");return;
    }
    if (mkdir(WW_TRAIN_DECISION,0700)) {app_http_error(fd,409,"已处理本次录音");return;}
    if (ww_train_write(WW_TRAIN_CONFIRM,"submit")) {
      rmdir(WW_TRAIN_DECISION);app_http_error(fd,503,"无法确认提交");return;
    }
    send_json(fd,"{\"ok\":true,\"state\":\"uploading\"}");return;
  }
  if (action==WW_CANCEL && can_cancel &&
      !mkdir(WW_TRAIN_DECISION, 0700)) {
    ww_play_release();
    if (ww_train_write(WW_TRAIN_CANCEL, "cancel")) rmdir(WW_TRAIN_DECISION);
    else {
      send_json(fd, "{\"ok\":true,\"state\":\"cancelling\"}");
      return;
    }
  }
  if (!access(WW_TRAIN_CANCEL, F_OK) && can_cancel)
    strcpy(status, "cancelling");
  if (can_submit && !access(WW_TRAIN_CONFIRM,F_OK)) strcpy(status,"uploading");
  const char *state = NULL, *detail = NULL;
  int err_http = 422;
  if (!strcmp(status, "verifying") || !strcmp(status, "recording") ||
      !strcmp(status, "uploading") || can_submit || !strcmp(status, "cancelling")) {
    state = status;
  } else {
    switch (atoi(status)) {
    case 0: if (!strcmp(status,"0")) state="saved"; else detail="录音状态异常"; break;
    case 29: detail="录音已过期，请重新录制"; break;
    case 23: err_http=409; detail="麦克风已静音，本次录音未提交"; break;
    case 24: err_http=409; detail="这条录音已存在，请返回市场核对数量，重复提交不会增加次数"; break;
    case 25: err_http=409; detail="该词暂不可用，请刷新列表"; break;
    case 13: err_http = 429; detail = "音频路径繁忙或今日训练提交已达上限，请稍后再试"; break;
    case 31: detail="AI 驳回，请在模型市场试听后重新录制"; break;
    case 30: err_http = 403; detail = "请重新进入模型市场，阅读并同意用户告知"; break;
    case 34: err_http = 503; detail = "音箱暂时未能读取账号或设备信息，请稍后重试"; break;
    case 35: err_http = 403; detail = "音箱账号或设备信息不一致，请确认米家绑定并重新检查"; break;
    case 15: err_http = 403; detail = "请确认音箱已登录小米账号且账号未切换"; break;
    case 32: err_http = 503; detail = "未收到小米注册核验结果，请检查音箱网络后重试"; break;
    case 33: err_http = 403; detail = "小米注册核验未通过，请在米家确认音箱在线且绑定正确"; break;
    case 28: err_http=403;detail="该功能暂不可用。";break;
    case 26: err_http=403;detail="账号与已授权音箱不匹配，或设备时间异常";break;
    case 16: err_http = 403; detail = "该设备尚未获准提交"; break;
    case 20: err_http = 422; detail = "录音暂不可用，请重试"; break;
    case 21: err_http = 422; detail = "录音不完整或声音太轻，请在提示音后重新录制"; break;
    case 22: state = "cancelled"; break;
    default: err_http = 502; detail = "训练录音上传失败，请检查网络后重试"; break;
    }
  }
  if (detail) {
    app_http_error(fd, err_http, detail);
    return;
  }
  char json[88];
  snprintf(json, sizeof json, "{\"ok\":true,\"state\":\"%s\"}", state);
  send_simple(fd, 200, "OK", "application/json; charset=utf-8", json, strlen(json), "Cache-Control: no-store\r\n");
}

#include <openssl/sha.h>
/* The install request contains only the reviewed catalog identity, never script bytes. */
static void ww_install_script(int fd,const char *body,char *raw,size_t n) {
  char name[65]={0}, digest[65]={0}, actual[65], tag[LX06_SCRIPT_VERSION_MAX+1];
  unsigned char hash[SHA256_DIGEST_LENGTH];
  char *fw=NULL;
  size_t flen=0;
  if(n<10 || n>524288 || memcmp(raw,"#!/bin/sh\n",10) || memchr(raw,0,n) || memchr(raw,'\r',n) ||
     app_json_str(body,"filename",name,sizeof(name)) || !app_name_safe(name) || strlen(name)<4 ||
     strcmp(name+strlen(name)-3,".sh") || app_json_str(body,"sha256",digest,sizeof(digest)) ||
     !SHA256((unsigned char*)raw,n,hash)) {
    app_http_error(fd,422,"无效的脚本文件");return;
  }
  for(size_t i=0;i<sizeof(hash);++i)snprintf(actual+2*i,3,"%02x",hash[i]);
  if(strcmp(digest,actual)){app_http_error(fd,422,"脚本校验失败，请刷新列表");return;}
  app_script_version((unsigned char*)raw,n,tag);
  if(file_read_all("/lx06-firmware-version",&fw,&flen) || !fw || !flen){
    free(fw);app_http_error(fd,409,"无法读取固件版本");return;
  }
  while(flen && (fw[flen-1]=='\r'||fw[flen-1]=='\n'))flen--;
  int match=tag[0] && strlen(tag)==flen && !memcmp(tag,fw,flen);
  free(fw);
  if(!match){app_http_error(fd,409,"脚本版本与音箱固件不一致");return;}
  if(app_marker_flags((unsigned char*)raw,n)&(APP_RUN_ROOT|APP_INSTALL_ROOT)){
    app_http_error(fd,403,"市场脚本不能申请 root 权限");return;
  }
  char header[180];
  snprintf(header,sizeof(header),"POST /api/apps HTTP/1.1\r\nContent-Type: multipart/form-data; boundary=%s\r\n\r\n",actual);
  char *form=malloc(n+512);
  if(!form){app_http_error(fd,503,"内存不足");return;}
  size_t used=(size_t)snprintf(form,350,"--%s\r\nContent-Disposition: form-data; name=\"file\"; filename=\"%s\"\r\n\r\n",actual,name);
  memcpy(form+used,raw,n);used+=n;
  used+=(size_t)snprintf(form+used,150,"\r\n--%s--\r\n",actual);
  h_apps_upload(fd,header,form,used,1,NULL);
  free(form);
}

#ifdef LX06_DATA_MODELS
#include "model-api.inc"
#endif
static void h_market(int fd,const char *query,const char *body){
  if (!query || (
#ifdef LX06_DATA_MODELS
      strcmp(query,"download") && strcmp(query,"remove") &&
#endif
      strcmp(query,"review") && strcmp(query,"reviewPlay") && strcmp(query,"reviewStop") &&
      strcmp(query,"notice") && strcmp(query,"accept") &&
      strcmp(query,"list") && strcmp(query,"create") && strcmp(query,"alias") &&
      strcmp(query,"repairDraft") && strcmp(query,"recipient") && strcmp(query,"repair") &&
      strcmp(query,"inbox") && strcmp(query,"markread") && strcmp(query,"visibility") &&
      strcmp(query,"scripts") && strcmp(query,"publish") && strcmp(query,"preview") && strcmp(query,"install")) ||
      !body || *body!='{' || strlen(body)>(!strcmp(query,"publish")?704000u:!strcmp(query,"repair")?16384u:512u)) {
    app_http_error(fd,400,"请求无效或脚本过大"); return;
  }
  if (!strcmp(query,"reviewPlay") || !strcmp(query,"reviewStop")) {
    char id[33];
    if (app_json_str(body,"id",id,sizeof id) || !ww_train_id_valid(id)) {
      app_http_error(fd,400,"试听请求无效");return;
    }
    if (!strcmp(query,"reviewStop")) {
      if (!strcmp(ww_rejected_play,id)) ww_play_release();
      send_json(fd,"{\"ok\":true}");return;
    }
    /* Never interrupt a pending training job, including its local preview. */
    int lock=open(WW_TRAIN_JOB "/lock",O_RDWR|O_NOFOLLOW|O_CLOEXEC);
    if ((lock<0 && errno!=ENOENT) || (lock>=0 && flock(lock,LOCK_EX|LOCK_NB))) {
      if (lock>=0) close(lock);
      app_http_error(fd,409,"正在录音，请稍后再试听");return;
    }
    if (lock>=0) close(lock);
    ww_play_release();
    strcpy(ww_rejected_play,id);
    ww_play_start(fd);return;
  }
  char acceptance[96];
  if (!strcmp(query,"accept")) {
    char challenge[65];
    if (app_json_str(body,"challenge",challenge,sizeof challenge) || strlen(challenge)!=64 ||
        strspn(challenge,"0123456789abcdef")!=64) {
      app_http_error(fd,400,"请重新核验音箱账号"); return;
    }
    snprintf(acceptance,sizeof acceptance,"{\"challenge\":\"%s\"}",challenge);
    body=acceptance;
  }
  int lock=open("/tmp/lx06-market.lock",O_CLOEXEC|O_CREAT|O_NOFOLLOW|O_RDWR,0600);
  if(lock<0 || flock(lock,LOCK_EX|LOCK_NB)){
    if(lock>=0)close(lock);
    app_http_error(fd,429,"正在读取市场，请稍后重试"); return;
  }
  pid_t child=fork();
  if (!child) {
    signal(SIGCHLD,SIG_DFL);
    ww_sample_close_fds(fd,lock,-1);
    char tmp[]="/tmp/lx06-publish.XXXXXX";
    int repair=!strcmp(query,"repair"), draft=!strcmp(query,"repairDraft");
    if (repair || draft) {
      char *payload=malloc(16384);
      if (!payload) {app_http_error(fd,503,"内存不足");_exit(1);}
      if (repair_request(fd,body,draft,payload,16384)) _exit(1);
      if (draft) {send_json(fd,payload);_exit(0);}
      body=payload;
    }
    int publish=!strcmp(query,"publish") || repair,install=!strcmp(query,"install");
#ifdef LX06_DATA_MODELS
    int download=!strcmp(query,"download");
    char request[1536],word[32],version[65]={0};
    if(!strcmp(query,"list") && strstr(body,"\"updates\"")){
      char sync[4];
      if(app_json_str(body,"sync_models",sync,sizeof sync)){
        app_http_error(fd,400,"市场参数错误");_exit(1);
      }
      if(!strcmp(sync,"1")){
        if(!ww_market_snapshot(request,sizeof request,body)){
          app_http_error(fd,500,"模型读取失败");_exit(1);
        }
        body=request;
      }
    }
    size_t local_size=0,expected=OWW_COMPACT_SIZE;
    unsigned head_id=0;
    if(download || !strcmp(query,"remove")){
      if(app_json_str(body,"word",word,sizeof(word)) || !(head_id=ww_download_id(word))){
        app_http_error(fd,400,"未知模型");_exit(1);
      }
      if(!download){ww_model_change(fd,word,NULL,0);_exit(0);}
      /* Avoid downloading a new model when full. Recheck under the install lock. */
      if(oww_stored_mask()==OWW_HEAD_MASK && !ww_model_bit(word)){
        app_http_error(fd,409,WW_MODEL_FULL);_exit(1);
      }
      int supplied=0;
      if(app_json_strx(body,"version",version,sizeof version,&supplied) ||
         (supplied && (strlen(version)!=64 || strspn(version,"0123456789abcdef")!=64))){
        app_http_error(fd,400,"模型版本无效");_exit(1);
      }
      const unsigned char *pack=ww_map_model(&local_size);
      if(pack){
        expected=local_size;
        munmap((void*)pack,local_size);
      }
      if(head_id) expected=OWW_HEAD_MAX+(local_size?0:OWW_COMPACT_SIZE);
      body=request;
    }
#else
    int download=0;
#endif
    size_t limit=(install || !strcmp(query,"preview"))?704000u:(!strcmp(query,"review")?180000u:16384u);
    if (!strcmp(query,"inbox") || !strcmp(query,"scripts")) limit=65536;
#ifdef LX06_DATA_MODELS
    if(download && (!local_size || head_id)) limit=expected+32; /* part header plus overflow check */
#endif
    char *buf=malloc(limit+1);
    int p[2];
    if(!buf || pipe(p)){app_http_error(fd,503,"音箱内存不足");_exit(1);}
    if(publish){
      int f=mkstemp(tmp);
      if(f<0 || wake_log_write_all(f,body,strlen(body)) || close(f)){
        if(f>=0)unlink(tmp);
        app_http_error(fd,507,"临时空间不足");_exit(1);
      }
    }
    int status=-1;
    size_t total=0;
    /* Keep interrupted transfers in RAM only. Sign each resume and check its offset. */
    size_t offset=0;
    for(int attempt=0;attempt<(download?5:1);++attempt){
#ifdef LX06_DATA_MODELS
      if(download)snprintf(request,sizeof request,
          "{\"engine\":\"%s\",\"word\":\"%s\",\"have\":\"%s\",\"offset\":%zu%s%s%s}",
          "oww-mlp2",word,
          local_size?oww_expected_sha(local_size):"",offset,
          *version?",\"version\":\"":"",version,*version?"\"":"");
#endif
      if(attempt && pipe(p)){app_http_error(fd,503,"无法重新下载模型");_exit(1);}
      pid_t task=fork();
      if (!task) {
        close(p[0]);close(fd);close(lock);
        if(dup2(p[1],1)<0)_exit(1);
        close(p[1]);
        execl("/bin/sh","sh","-c",ww_market_script,"lx06",query,publish?tmp:body,(char*)NULL);
        _exit(1);
      }
      close(p[1]);
      total=offset;
      while(total<limit){
        ssize_t n=read(p[0],buf+total,limit-total);
        if(n<0 && errno==EINTR)continue;
        if(n<=0)break;
        total+=(size_t)n;
      }
      close(p[0]);
      status=-1;
      if(task>0){while(waitpid(task,&status,0)<0 && errno==EINTR){}}
      if(!download)break;
#ifdef LX06_DATA_MODELS
      size_t received=total-offset;
      if(received && buf[offset]=='{' && buf[total-1]=='}'){
        memmove(buf,buf+offset,received);
        total=received;
        break;
      }
      if(!head_id && !offset && !status && ww_reuse_matches(buf,total,local_size))break;
      char prefix[32];
      size_t header=snprintf(prefix,sizeof prefix,"LX06-PART-%08x:",(unsigned)offset);
      if(received>header && !memcmp(buf+offset,prefix,header)){
        memmove(buf+offset,buf+offset+header,received-header);
        total-=header;
        if(head_id ? ww_head_payload(buf,total,head_id,!local_size)!=0 :
           total==expected && oww_digest_ok(buf,total)){status=0;break;}
        offset=total<expected?total:0;
      }else if(!head_id && !offset && !status && total==expected && oww_digest_ok(buf,total))break;
      status=-1;
#endif
      usleep(350000);
    }
    if(publish)unlink(tmp);
    buf[total]=0;
    if(total && buf[0]=='{' && buf[total-1]=='}')send_json(fd,buf);
#ifdef LX06_DATA_MODELS
    else if(download && status==0 && total) {
      if(!ww_version_matches(buf,ww_head_payload(buf,total,head_id,!local_size),version)){
        app_http_error(fd,502,"模型版本校验失败");_exit(1);
      }
      ww_model_change(fd,word,buf,total);
    }
#endif
    else if(install && status==0 && total)ww_install_script(fd,body,buf,total);
    else app_http_error(fd,502,"市场暂时无法连接");
    _exit(0);
  }
  close(lock);
  if(child<0)app_http_error(fd,503,"音箱忙，请稍后重试");
}
