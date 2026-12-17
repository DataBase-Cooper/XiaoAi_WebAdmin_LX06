#!/usr/bin/env python3
"""reverse_v13.py — 把 build_webd_v13 的 11 处修改逆向打回，生成基线 webd.c
用法: python reverse_v13.py <src.webd.c> <out.webd.c>
"""
import sys

R = [
    # (new_string, old_string)  —— 从 V13 改回 V22 基线
    ("""#define MAXBODY   (10 * 1024 * 1024)  /* 上传上限 10MB（V13：LX06 单文件从 4MB 放宽，
                                         连接缓冲按需扩容，普通请求仍只占小缓冲） */""",
     """#define MAXBODY   (4 * 1024 * 1024)   /* 上传上限 4MB（3MB 部署脚本留足余量） */"""),
    ("""  fseek(f, 0, SEEK_END); sz = ftell(f); fseek(f, 0, SEEK_SET);
  if (sz < 0 || sz > (12 * 1024 * 1024)) { fclose(f); return -1; }""",
     """  fseek(f, 0, SEEK_END); sz = ftell(f); fseek(f, 0, SEEK_SET);
  if (sz < 0 || sz > (8 * 1024 * 1024)) { fclose(f); return -1; }"""),
    ("  if (sa > (12 * 1024 * 1024)) return 1;",
     "  if (sa > (8 * 1024 * 1024)) return 1;"),
    ("""  fseek(f, 0, SEEK_END); sz = ftell(f); fseek(f, 0, SEEK_SET);
  if (sz < 0 || sz > (12 * 1024 * 1024)) { fclose(f); return; }""",
     """  fseek(f, 0, SEEK_END); sz = ftell(f); fseek(f, 0, SEEK_SET);
  if (sz < 0 || sz > (4 * 1024 * 1024)) { fclose(f); return; }"""),
    ('send_err(fd, 413, "Too Large", "{\\"ok\\":false,\\"error\\":\\"文件为空或超过 10MB\\"}");',
     'send_err(fd, 413, "Too Large", "{\\"ok\\":false,\\"error\\":\\"文件为空或超过 4MB\\"}");'),
    ('          "{\\"ok\\":false,\\"error\\":\\"文件为空或超过 10MB\\"}");',
     '          "{\\"ok\\":false,\\"error\\":\\"文件为空或超过 4MB\\"}");'),
    ("""  size_t buflen;
  size_t bufcap;        /* buf 可用容量（V13：按需扩容，普通请求只占 64KB） */
  int have_head;""",
     """  size_t buflen;
  int have_head;"""),
    ("  c->fd = -1; c->buflen = 0; c->bufcap = 0; c->have_head = 0; c->head_end = 0;",
     "  c->fd = -1; c->buflen = 0; c->have_head = 0; c->head_end = 0;"),
    ("""      if (!c->buf) {
        /* V13：先给小缓冲（64KB），解析出 Content-Length 后按需 realloc
           到 bodyorig+MAXHDR（上限 MAXBODY+MAXHDR=10MB+16K）。普通页面/API
           请求不占 10MB，只有大文件上传才扩容。 */
        c->buf = (char *)malloc(65536 + 1);
        c->bufcap = 65536;
        if (!c->buf) { conn_close(c); continue; }
      }
      space = c->bufcap - c->buflen;
      if ((size_t)r > space) r = (ssize_t)space;
      memcpy(c->buf + c->buflen, rbuf, (size_t)r);
      c->buflen += (size_t)r;
      c->buf[c->buflen] = 0;
      /* body 超过当前缓冲容量：读满容量即停（多余字节留在 TCP 队列，
         响应后关连接），否则连接槽永久卡在「body 未齐」 */
      if (c->bodyorig > (long)(c->bufcap - c->head_end)) {
        if (c->buflen >= c->bufcap) c->bodywant = (long)(c->buflen - c->head_end);
      }""",
     """      if (!c->buf) {
        c->buf = (char *)malloc((size_t)MAXBODY + MAXHDR);
        if (!c->buf) { conn_close(c); continue; }
      }
      space = (size_t)MAXBODY + MAXHDR - c->buflen;
      if ((size_t)r > space) r = (ssize_t)space;
      memcpy(c->buf + c->buflen, rbuf, (size_t)r);
      c->buflen += (size_t)r;
      c->buf[c->buflen] = 0;
      /* body 超过缓冲（>MAXBODY）：读完缓冲容量即停（多余字节留在 TCP 队列，
         响应后关连接），否则连接槽永久卡在「body 未齐」 */
      if (c->bodyorig > (long)((size_t)MAXBODY + MAXHDR - c->head_end)) {
        if (c->buflen >= (size_t)MAXBODY + MAXHDR) c->bodywant = (long)(c->buflen - c->head_end);
      }"""),
    ("""        }
        /* V13：body 大小已知 → 按需扩容缓冲（普通请求维持 64KB 起步，
           大文件上传最多长到 10MB+16K）。realloc 失败按过大处理。 */
        {
          long need = c->bodyorig + (long)MAXHDR + 1;
          if (need > (long)MAXBODY + (long)MAXHDR + 1) need = (long)MAXBODY + (long)MAXHDR + 1;
          if ((long)c->buflen + 1 > need) need = (long)c->buflen + 1;
          if (c->bufcap < (size_t)need - 1) {
            char *nb = realloc(c->buf, (size_t)need);
            if (!nb) {
              send_err(c->fd, 413, "Too Large",
                "{\\"ok\\":false,\\"error\\":\\"内存不足或文件过大，请重试\\"}");
              conn_close(c);
              continue;
            }
            c->buf = nb;
            c->bufcap = (size_t)need - 1;
          }
        }
        if (c->buflen < c->head_end + (size_t)c->bodywant) continue;   /* body 未齐 */""",
     """        }
        if (c->buflen < c->head_end + (size_t)c->bodywant) continue;   /* body 未齐 */"""),
    ("""      /* 整体请求缓冲上限（文件级 10MB 检查在 h_apps_upload 内按 flen 判定；
         multipart 包装约 +200B，故这里放宽到 MAXBODY+MAXHDR，避免恰好 10MB
         的文件因包装字节被误拒 413）。 */""",
     """      /* 整体请求缓冲上限（文件级 4MB 检查在 h_apps_upload 内按 flen 判定；
         multipart 包装约 +200B，故这里放宽到 MAXBODY+MAXHDR，避免恰好 4MB
         的文件因包装字节被误拒 413）。 */"""),
    ("                               只按空闲计：10MB 上传持续有数据到达，不会被误杀。 */",
     "                               只按空闲计：4MB 上传持续有数据到达，不会被误杀。 */"),
]

def main():
    src, dst = sys.argv[1], sys.argv[2]
    t = open(src, encoding="utf-8").read()
    for i, (new, old) in enumerate(R):
        n = t.count(new)
        assert n == 1, f"patch #{i}: found {n} times"
        t = t.replace(new, old)
    open(dst, "w", encoding="utf-8", newline="").write(t)
    print("ok ->", dst)

if __name__ == "__main__":
    main()
