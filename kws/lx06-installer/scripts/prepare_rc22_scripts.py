"""Build rc22 uploads from rc21 private originals or sanitized Git templates.

Never executes an upload or edits historical inputs. Build xz_client with
scripts/build-armhf.sh in kws/scratch/xz-client-rewrite first.
"""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
from prepare_rc21_scripts import main as prepare
from replace_script_payload import replace_payload
from sanitize_script_payloads import decode, payload_groups

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input', type=Path, default=ROOT/'build/rc21-scripts')
    parser.add_argument('--output', type=Path, default=ROOT/'build/rc22-scripts')
    parser.add_argument('--client', type=Path, default=ROOT.parent/'scratch/xz-client-rewrite/build/armhf/xz_client')
    args = parser.parse_args()
    # Child Python generators must also decode Chinese declarations as UTF-8
    # on Windows, independent of its system code page.
    os.environ['PYTHONUTF8'] = '1'
    client = args.client.read_bytes()
    assert client.startswith(b'\x7fELF') and client[18:20] == b'\x28\x00', 'ARM client required'
    # The shared generator loads current declarations and provider-side code.
    sys.argv = [sys.argv[0], '--input', str(args.input), '--output', str(args.output)]
    prepare()
    path = args.output/'xz_watch.sh'
    data = replace_payload(path.read_bytes(), b'$WORK/xz_client.gz', client)
    assert b'XZ_INPUT_GAIN_DB' in data[:16384]
    assert b'XZ_INPUT_GAIN_DB' in decode(payload_groups(data)[b'$WORK/xz_client.gz'])
    path.write_bytes(data)
    subprocess.run(['sh', '-n', str(path)], check=True)
    import hashlib
    print(json.dumps(dict(version='V20261031.1-rc22', xiaozhi_client_sha256=hashlib.sha256(client).hexdigest(),
                          embedded_client_verified=True)))


if __name__ == '__main__':
    main()
