"""Pin the keeper ABI and original identity-name reader for host evidence only."""
import hashlib
import importlib.util
from pathlib import Path

DRAFT = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('identity_audit', DRAFT/'audit-writers.py')
audit = importlib.util.module_from_spec(spec)
spec.loader.exec_module(audit)
PINS = {'keeper.c': 'eba363a15ec8b400de7593791c7cf37ff97651959894a469f6576f795029024c',
        'keeper_client.h': '5f16fdc52be3d7fd66364fb262dad6e525b939bcb7f2fe4051d4868f5510580c'}


def extract(keeper, destination):
    keeper, destination = Path(keeper), Path(destination)
    if not str(destination.resolve()).startswith('/tmp/') or destination.exists():
        raise ValueError('new private TMP output required')
    texts, pins = {}, {}
    for name, expected in PINS.items():
        raw = keeper.with_name(name).read_bytes().replace(b'\r\n', b'\n')
        digest = hashlib.sha256(raw).hexdigest()
        if digest != expected:
            raise ValueError('review keeper identity source drift: '+name)
        texts[name] = raw.decode()
        pins[name] = digest
    # set_reply and answer establish that a successful START includes both its
    # pid/ticks and the job table. Keep those reviewed source anchors in evidence;
    # do not extract their daemon code or install an alternate keeper/transport.
    anchors = {name: audit.function(texts['keeper.c'], name)
               for name in ('valid_name', 'set_reply', 'answer')}
    text = ('/* HOST ONLY; original name reader, no daemon or RPC. */\n'
            '#ifndef LX06_RECOGNITION_EXTENSION_IDENTITY_FIXTURE\n'
            '#error "identity is fixture-only"\n#endif\n'+
            anchors['valid_name'].replace('valid_name(', 'rxj_original_name(', 1)+'\n')
    destination.write_text(text, encoding='utf-8')
    return dict(source_lf_sha256=pins,
                anchors_lf_sha256={k: hashlib.sha256(v.encode()).hexdigest() for k,v in anchors.items()},
                adapted_sha256=hashlib.sha256(text.encode()).hexdigest())
