/* Account-bound false wakes and training. */
static void ww_sample_close_fds(int keep1, int keep2, int keep3) {
  for (int inherited = 3; inherited < FD_SETSIZE; ++inherited)
    if (inherited != keep1 && inherited != keep2 && inherited != keep3) close(inherited);
}

static int ww_sample_worker(const char *script, const char *arg1, const char *arg2,
                            const char *arg3, const char *worker_input) {
  int pfd[2];
  if (pipe(pfd) != 0) return 20;
  pid_t pid = fork();
  if (pid < 0) {
    close(pfd[0]);
    close(pfd[1]);
    return 20;
  }
  if (!pid) {
    close(pfd[1]);
    int nullfd = open("/dev/null", O_RDWR | O_CLOEXEC);
    if (nullfd < 0 || dup2(pfd[0], 0) < 0 || dup2(nullfd, 1) < 0 || dup2(nullfd, 2) < 0)
      _exit(20);
    if (pfd[0] > 2) close(pfd[0]);
    if (nullfd > 2) close(nullfd);
    if (arg2 && *arg2)
      execl("/bin/sh", "sh", "-c", script, "lx06", arg1, arg2, arg3, (char *)NULL);
    else
      execl("/bin/sh", "sh", "-c", script, "lx06", arg1, (char *)NULL);
    _exit(20);
  }
  close(pfd[0]);
  if (worker_input && *worker_input) {
    size_t plen = strlen(worker_input);
    (void)wake_log_write_all(pfd[1], worker_input, plen);
  }
  (void)wake_log_write_all(pfd[1], "\n", 1);
  close(pfd[1]);
  int result;
  pid_t ended;
  do { ended = waitpid(pid, &result, 0); } while (ended < 0 && errno == EINTR);
  return ended == pid && WIFEXITED(result) ? WEXITSTATUS(result) : 20;
}

static int ww_sample_origin_ok(const char *head) {
  char intent[8], site[32], origin[400], host[320], expected[400];
  hdr_get(head, "X-LX06-Wake-Sample", intent, sizeof(intent));
  hdr_get(head, "Sec-Fetch-Site", site, sizeof(site));
  hdr_get(head, "Origin", origin, sizeof(origin));
  hdr_get(head, "Host", host, sizeof(host));
  if (strcmp(intent, "1") || !*host || (*site && strcmp(site, "same-origin"))) return 0;
  if (!*origin) return 1;
  snprintf(expected, sizeof(expected), "http://%s", host);
  if (!strcmp(origin, expected)) return 1;
  snprintf(expected, sizeof(expected), "https://%s", host);
  return !strcmp(origin, expected);
}

static void h_oww_wake_report(int fd, const char *query, const char *body) {
  uint64_t id;
  if (!query || strncmp(query, "id=", 3) || !ww_pair_number(query + 3, &id) ||
      !id || id > UINT32_MAX) {
    app_http_error(fd, 400, "录音编号无效");
    return;
  }
  char challenge[65];
  if (!body || app_json_str(body,"challenge",challenge,sizeof challenge) || strlen(challenge)!=64 ||
      strspn(challenge,"0123456789abcdef")!=64) {
    send_err(fd,403,"Forbidden","{\"ok\":false,\"code\":\"consent_required\",\"error\":\"请先阅读并同意用户告知\"}");
    return;
  }
  int dir = wake_log_open(0);
  struct wake_log_entry entry;
  int rec = dir >= 0 ? wake_log_read(dir, id % WAKE_LOG_LIMIT, &entry) : -1;
  if (dir >= 0) close(dir);
  if (rec < 0 || entry.id != id || !entry.bytes || (entry.result & WAKE_LOG_MISSED)) {
    if (rec >= 0) close(rec);
    app_http_error(fd, 404, "未找到可上报的唤醒录音");
    return;
  }
  const char *word = ww_log_report_word(entry.word);
  if (!word) {
    close(rec);
    app_http_error(fd, 400, "该唤醒词暂不支持上报");
    return;
  }
  int guard = open("/tmp/lx06-wake-report-request.lock", O_RDWR | O_CREAT | O_CLOEXEC | O_NOFOLLOW, 0600);
  if (guard < 0 || flock(guard, LOCK_EX | LOCK_NB)) {
    if (guard >= 0) close(guard);
    close(rec);
    app_http_error(fd, 429, "上报正在处理，请稍后再试");
    return;
  }
  pid_t worker = fork();
  if (!worker) {
    signal(SIGCHLD, SIG_DFL);
    ww_sample_close_fds(fd, rec, guard);
    if (fcntl(fd, F_SETFD, FD_CLOEXEC) < 0) _exit(1);
    int code = 20;
    char name[] = "/tmp/lx06-wake-report.XXXXXX";
    int output = mkstemp(name);
    if (output >= 0) {
      unsigned char wav[44];
      ww_log_wav_header(wav, entry.bytes);
      int saved = !wake_log_write_all(output, wav, sizeof wav) &&
                  !ww_log_copy_pcm(output, rec, entry.bytes);
      if (close(output)) saved = 0;
      close(rec);
      if (saved)
        code = ww_sample_worker(ww_market_script, "negative", word, name, challenge);
      unlink(name);
    }
    close(guard);
    if (!code) send_json(fd, "{\"ok\":true}");
    else if (code == 31) app_http_error(fd,422,"AI 驳回，请进入模型市场试听这条录音");
    else if (code == 30) send_err(fd,403,"Forbidden","{\"ok\":false,\"code\":\"consent_required\",\"error\":\"请重新核验账号并确认提交\"}");
    else if (code == 28) app_http_error(fd,403,"该功能暂不可用。");
    else if (code == 27) app_http_error(fd,429,"该小米账号今日误唤提交已达上限，请明天再试");
    else if (code == 26) app_http_error(fd,403,"音箱和账号绑定验证失败，请核对账号、时间及设备授权");
    else if (code == 16) send_err(fd,403,"Forbidden","{\"ok\":false,\"code\":\"enrollment_required\",\"error\":\"请先绑定音箱上的小米账号，再提交误唤录音\"}");
    else if (code == 32) app_http_error(fd, 503, "未收到小米注册核验结果，请检查音箱网络后重试上传");
    else if (code == 33) app_http_error(fd, 403, "小米注册核验未通过，请在米家确认音箱在线且绑定正确");
    else if (code == 34) app_http_error(fd, 503, "音箱暂时未能读取账号或设备信息，请稍后重试");
    else if (code == 35) app_http_error(fd, 403, "音箱账号或设备信息不一致，请确认米家绑定并重新检查");
    else if (code == 15) app_http_error(fd, 403, "请确认音箱在线、已登录小米账号且注册有效");
    else if (code == 24) send_err(fd,409,"Conflict","{\"ok\":false,\"code\":\"duplicate\",\"error\":\"这条录音已提交，不重复计算贡献\"}");
    else if (code == 13) app_http_error(fd, 429, "提交过于频繁或今日已达上限，请稍后再试");
    else app_http_error(fd, 502, "误唤上报失败，请检查网络后重试");
    _exit(0);
  }
  close(rec);
  close(guard);
  if (worker < 0) app_http_error(fd, 503, "暂时无法上报录音，请重试");
}
