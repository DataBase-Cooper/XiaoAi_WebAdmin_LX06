"""Build the separate startup-diagnostic broker without changing frozen v1.

No identity, cloud, Engine lifecycle or device operation occurs in this build.
The worker is unchanged; diagnostic stderr contains only fixed labels/numbers.
"""
from pathlib import Path
import argparse
import hashlib
import json
import build_native_tts_session_backend as backend


def main(name):
    vendor=backend.baseline.VENDOR
    manifest=json.loads((vendor/'provenance.json').read_text())
    for source,metadata in manifest['files'].items():
        assert hashlib.sha256((vendor/source).read_bytes()).hexdigest()==metadata['sha256']
    backend.INPUTS[0]='runtime/model-adapter/experiments/native-tts-broker-diagnostic.c'
    backend.INPUTS.append(str(Path(__file__).resolve().relative_to(backend.ROOT)))
    backend.main(name)
    out=backend.baseline.WORK/name
    (out/'diagnostic-policy.json').write_text(json.dumps(dict(
        separate_broker_source=True,frozen_first_broker_changed=False,
        worker_unchanged=True,protocol_unchanged=True,
        stderr='Fixed startup stage labels and integer metadata only; never child stderr/payload/path/environment.',
        original_broker_source_sha256='8d7cf05dc34e863bf15686c89074c8ab47382002db520cdff3b8520217c807a0',
        original_broker_binary_sha256='561339c25bb467f32d7c2efbd056fbb74866149fe2b9c4e40d73acfc9e3403f7',
        vendor_manifest_sha256=hashlib.sha256((vendor/'provenance.json').read_bytes()).hexdigest(),
        vendor_files_verified=len(manifest['files']),device_access=False,cloud_request=False
    ),indent=2)+'\n')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output-name',required=True)
    main(parser.parse_args().output_name)
