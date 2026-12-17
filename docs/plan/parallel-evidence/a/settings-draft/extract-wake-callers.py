"""Pinned original automatic binding callers, for private host fixtures only."""
import hashlib
import importlib.util
from pathlib import Path
import re

DRAFT = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('wake_callers_readers', DRAFT/'extract-wake-review.py')
readers = importlib.util.module_from_spec(spec)
spec.loader.exec_module(readers)
NATIVE_PIN = 'b711f7c89b0b4988e0e5874f35ce6678bade2ce3a8971f40f1175e82b0973335'


def extract(webd, native, official, destination, event, *, bound=False, recognition=False,
            publication=False, consumption=False):
    if recognition and not bound:
        raise ValueError('recognition caller requires effective bound variant')
    if publication and not recognition:
        raise ValueError('publication caller requires recognition variant')
    if consumption and not publication:
        raise ValueError('consumption caller requires publication variant')
    sources = [Path(p).read_bytes().replace(b'\r\n', b'\n') for p in (webd, native, official)]
    expected = [readers.audit.PINS['hooks/webd/webd.c'], NATIVE_PIN, readers.OFFICIAL_PIN]
    if any(hashlib.sha256(raw).hexdigest() != pin for raw, pin in zip(sources, expected)):
        raise ValueError('original binding caller drift')
    paths = [Path(p).resolve() for p in (destination, event)]
    if any(not str(p).startswith('/tmp/') or re.search(r'["\\\n\r]', str(p)) for p in paths):
        raise ValueError('private TMP paths required')
    if paths[0] == paths[1] or paths[0].exists():
        raise ValueError('distinct new private output required')
    blocks = {'lx06_bind_poll': readers.audit.function(sources[0].decode(), 'lx06_bind_poll'),
              'bind_intercept': readers.audit.function(sources[1].decode(), 'bind_intercept')}
    if bound:
        old = '  channel = (state == LX06_BIND_ARMED) && lx06_local_channel_armed_at(APPPERSIST, id);'
        if blocks['lx06_bind_poll'].count(old) != 1:
            raise ValueError('original binding channel boundary drift')
        blocks['lx06_bind_poll'] = blocks['lx06_bind_poll'].replace(old,
            '  /* ISOLATED variant: actual current target -> same effective cfg. */\n'
            '  if (state == LX06_BIND_ARMED && lx06_official_kws_enabled()) {\n'
            '    if (cr_bound_handoff(id)) ww_log("BIND action=EFFECTIVE-FAIL link=%s", id);\n'
            '    return;\n  }\n  channel = 0;')
    if recognition:
        # Both decisions precede the original native record/preempt/signal and
        # the poll's original route decision. No new automatic binding writer.
        for name in ('lx06_bind_poll', 'bind_intercept'):
            old = 'lx06_official_bind_decide_at('
            if blocks[name].count(old) != 1:
                raise ValueError('original binding decision boundary drift')
            blocks[name] = blocks[name].replace(old, 'cr_recognition_bind_decide_at(')
        blocks['lx06_bind_poll'] = blocks['lx06_bind_poll'].replace(
            'cr_bound_handoff(id)', 'cr_recognition_handoff(id)')
        event_end = "  if (id[n - 1] == '\\n') id[n - 1] = 0;"
        decision = '  state = cr_recognition_bind_decide_at(LX06_OFFICIAL_BIND_PATH, APPPERSIST, id, sizeof(id));'
        if blocks['lx06_bind_poll'].count(event_end) != 1 or blocks['lx06_bind_poll'].count(decision) != 1:
            raise ValueError('original event target boundary drift')
        blocks['lx06_bind_poll'] = blocks['lx06_bind_poll'].replace(event_end,
            event_end+'\n  char selected_id[65]; strcpy(selected_id, id);')
        blocks['lx06_bind_poll'] = blocks['lx06_bind_poll'].replace(decision,
            decision+'\n  if (state == LX06_BIND_ARMED && strcmp(selected_id, id)) return;')
    for name in ('lx06_local_channel_armed_at', 'lx06_official_bind_signal_at'):
        text = sources[2].decode()
        start = re.search(r'(?m)^static inline int '+name+r'\(', text)
        if start is None:
            raise ValueError('original binding helper missing')
        end = re.search(r'(?m)^}\s*$', text[start.start():])
        if end is None:
            raise ValueError('original binding helper boundary missing')
        blocks[name] = text[start.start():start.start()+end.end()]
    if publication:
        # Explicit HOST variant only. Publish before suppressing the original
        # callback or issuing record/preemption effects. A failed signal cannot
        # be treated as an accepted binding. No change to forward_wake itself.
        signal = ('    if (lx06_official_bind_signal_at(LX06_OFFICIAL_BIND_EVENT, id) != 0)\n'
                  '        syslog(LOG_ERR, "lx06-native: official bind signal failed");')
        record = '    record_wake("official", event, angle);'
        body = blocks['bind_intercept']
        if body.count(signal) != 1 or body.count(record) != 1:
            raise ValueError('original publication ordering boundary drift')
        body = body.replace(signal+'\n', '')
        blocks['bind_intercept'] = body.replace(record,
            '    if (lx06_official_bind_signal_at(LX06_OFFICIAL_BIND_EVENT, id) != 0) {\n'
            '        syslog(LOG_ERR, "lx06-native: official bind signal failed");\n'
            '        return 0;\n    }\n'+record)
        # The original fixed TMP name must not truncate an existing file or
        # block opening a FIFO. Only a freshly created temporary is ours to
        # unlink. The existing atomic rename / latest mailbox semantics remain.
        old = 'O_WRONLY | O_CREAT | O_TRUNC | O_CLOEXEC | O_NOFOLLOW, 0644'
        body = blocks['lx06_official_bind_signal_at']
        if body.count(old) != 1:
            raise ValueError('original signal temporary boundary drift')
        blocks['lx06_official_bind_signal_at'] = body.replace(old,
            'O_WRONLY | O_CREAT | O_EXCL | O_CLOEXEC | O_NOFOLLOW | O_NONBLOCK, 0600')
    if consumption:
        # Read/claim before the original decision and one terminal start
        # attempt. No replay after the claim, queue or new event wire shape.
        old = ('  int fd, n, state, channel, route;\n'
               '  fd = open(LX06_OFFICIAL_BIND_EVENT, O_RDONLY | O_CLOEXEC);\n'
               '  if (fd < 0) return;\n'
               '  n = (int)read(fd, id, sizeof(id) - 1);\n'
               '  close(fd);\n'
               '  unlink(LX06_OFFICIAL_BIND_EVENT);\n'
               '  if (n <= 0) return;\n'
               '  id[n] = 0;\n'
               "  if (id[n - 1] == '\\n') id[n - 1] = 0;")
        body = blocks['lx06_bind_poll']
        if body.count(old) != 1:
            raise ValueError('original consumption boundary drift')
        blocks['lx06_bind_poll'] = body.replace(old,
            '  int state, channel, route;\n'
            '  if (rec_mailbox_take_at(LX06_OFFICIAL_BIND_EVENT, id, sizeof(id))) return;')
    # Original mode retains the same writer guard. The explicit bound variant
    # above hands the selected target to the single effective-object adapter.
    # Device launch/audio/session/log calls remain inert fixture hooks.
    output = ('/* Original caller bodies. No route registration or native callback. */\n'
              '#ifndef LX06_WAKE_CALLER_FIXTURE\n#error "wake caller is fixture-only"\n#endif\n'
              + ('#ifndef LX06_BOUND_CALLER_FIXTURE\n#error "bound caller is fixture-only"\n#endif\n'
                 'static int cr_bound_handoff(const char *);\n' if bound else '') +
              ('#ifndef LX06_RECOGNITION_BINDING_FIXTURE\n#error "recognition binding is fixture-only"\n#endif\n'
               'static int cr_recognition_bind_decide_at(const char *,const char *,char *,size_t);\n'
               'static int cr_recognition_handoff(const char *);\n' if recognition else '') +
              ('#ifndef LX06_RECOGNITION_PUBLICATION_FIXTURE\n#error "recognition publication is fixture-only"\n#endif\n'
               if publication else '') +
              '#undef LX06_OFFICIAL_BIND_EVENT\n'
              f'#define LX06_OFFICIAL_BIND_EVENT "{paths[1]}"\n'
              + ('#ifndef LX06_RECOGNITION_CONSUMPTION_FIXTURE\n#error "recognition consumption is fixture-only"\n#endif\n'
                 '#include "recognition-mailbox.inc"\n' if consumption else '') +
              '#define LX06_BIND_APPS APPPERSIST\n#define rename wm_guarded_rename\n' +
              '\n'.join(blocks[n] for n in ('lx06_local_channel_armed_at', 'lx06_official_bind_signal_at')) +
              '\n#undef rename\n' + '\n'.join(blocks[n] for n in ('lx06_bind_poll', 'bind_intercept')) + '\n')
    paths[0].write_text(output, encoding='utf-8')
    return {name: hashlib.sha256(block.encode()).hexdigest() for name, block in blocks.items()}
