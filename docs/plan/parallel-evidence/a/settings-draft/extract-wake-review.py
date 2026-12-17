"""Pinned ORIGINAL wake parser and official readers; new private TMP only."""
import hashlib
import importlib.util
from pathlib import Path
import re

DRAFT = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('wake_review_audit', DRAFT / 'audit-writers.py')
audit = importlib.util.module_from_spec(spec)
spec.loader.exec_module(audit)
OFFICIAL_PIN = '2838070ba3bfb6a2eb48f2b206ad83562f77a396d8855e061b5386d231321b80'
IO_GUARD = r'''
/* Observe only I/O failure; ORIGINAL parsing/default semantics stay below. */
static int wake_review_io_failed;
static FILE *wake_review_fopen(const char *path,const char *mode) {
    FILE *f=fopen(path,mode);
    if(!f&&errno!=ENOENT) wake_review_io_failed=1;
    return f;
}
static int wake_review_fclose(FILE *f) {
    if(ferror(f)) wake_review_io_failed=1;
    int rc=fclose(f);if(rc) wake_review_io_failed=1;return rc;
}
static int wake_review_open(const char *path,int flags) {
    int fd=open(path,flags);if(fd<0&&errno!=ENOENT) wake_review_io_failed=1;return fd;
}
static ssize_t wake_review_read(int fd,void *bytes,size_t count) {
    ssize_t n=read(fd,bytes,count);if(n<0) wake_review_io_failed=1;return n;
}
static int wake_review_close(int fd) {
    int rc=close(fd);if(rc) wake_review_io_failed=1;return rc;
}
#define fopen wake_review_fopen
#define fclose wake_review_fclose
#define open wake_review_open
#define read wake_review_read
#define close wake_review_close
'''


def extract(webd, official, destination):
    raw = Path(webd).read_bytes().replace(b'\r\n', b'\n')
    other = Path(official).read_bytes().replace(b'\r\n', b'\n')
    if (hashlib.sha256(raw).hexdigest() != audit.PINS['hooks/webd/webd.c'] or
            hashlib.sha256(other).hexdigest() != OFFICIAL_PIN):
        raise ValueError('review original wake reader drift')
    destination = Path(destination)
    if not str(destination.resolve()).startswith('/tmp/') or destination.exists():
        raise ValueError('new private TMP output required')
    text = raw.decode('utf-8')
    start = text.index('typedef struct {', text.index('#define WW_MAXWORDS'))
    end = text.index('} ww_word_t;', start) + len('} ww_word_t;')
    blocks = {'ww_word_t': text[start:end]}
    for name in ('ww_cjk3', 'ww_name_ok', 'ww_read_conf'):
        blocks[name] = audit.function(text, name)
    text = other.decode('utf-8')
    for name in ('lx06_bind_name_ok', 'lx06_official_kws_enabled_at', 'lx06_official_bind_read_at'):
        match = re.search(r'(?m)^static inline int ' + name + r'\(', text)
        end = re.search(r'(?m)^}\s*$', text[match.start():])
        blocks[name] = text[match.start():match.start() + end.end()]
    destination.write_text('/* Exact original A readers. */\n'
        '#ifndef LX06_WAKE_REVIEW_FIXTURE\n#error "wake review is fixture-only"\n#endif\n'
        '#define WW_MAXWORDS 6\nstatic const char *wake_review_conf_path;\n'
        '#define WWCONF wake_review_conf_path\n' + IO_GUARD + '\n'.join(blocks.values()) +
        '\n#undef WWCONF\n#undef fopen\n#undef fclose\n#undef open\n#undef read\n#undef close\n', encoding='utf-8')
    return {name: hashlib.sha256(block.encode()).hexdigest() for name, block in blocks.items()}
