"""Build the separate nominated-cache candidate and run no-network Factory smoke.

The strict facade and first URL candidate remain fingerprinted and unchanged.
Only a later controller-run --url-probe permits the nominated official caches.
"""
from pathlib import Path
import argparse
import hashlib
import build_native_tts_process_experiment as runner

ROOT=Path(__file__).resolve().parents[1]
FROZEN_SOURCE='runtime/model-adapter/experiments/native-tts-process.cpp'
NEW_HEADER='runtime/model-adapter/experiments/native-sdk-nominated-cache.hpp'

def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()

def main(name):
 assert sha(ROOT/FROZEN_SOURCE)=='1086a6eddfc0f0cc789f2e329defd3309a17174168d5a1be5484ffda3a205332'
 assert sha(ROOT/NEW_HEADER)=='fd8cb236cb1d36c9c355ad94b81ada885fd097515fddd8b05a733bdfb9f0c5a8'
 runner.INPUTS[0]='runtime/model-adapter/experiments/native-tts-process-nominated.cpp'
 runner.INPUTS.extend([NEW_HEADER,str(Path(__file__).relative_to(ROOT)),
                       str(Path(runner.__file__).relative_to(ROOT)),FROZEN_SOURCE])
 runner.main(name)

if __name__=='__main__':
 parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--output-name',required=True)
 main(parser.parse_args().output_name)
