"""Build private companion uploads without executing/deploying any upload.

Old releases and personal settings are immutable input; source export separately
redacts credentials. Root-private build output is not a GitHub asset.
"""
import argparse
import json
from pathlib import Path
import shutil
import subprocess
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'runtime/model-adapter'))
from voice_settings import integrate
from build_accounts import build
from build_deepseek_login import build as deepseek

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input',type=Path,default=ROOT/'build/releases/LX06Installer-V20261031.1-rc20/用户脚本',
                        help='Private originals, or the public rc20 versioned templates')
    parser.add_argument('--output',type=Path,default=ROOT/'build/rc21-scripts')
    args=parser.parse_args();old=args.input;out=args.output
    assert old.resolve()!=out.resolve(),'preserve the input scripts'
    assert all((old/n).is_file() for n in ('chatgpt_account.sh','deepseek_account.sh','doubao_watch.sh','xz_watch.sh','door_open.sh'))
    out.mkdir(exist_ok=True,parents=True)
    build(out,speed_runtime='account_speed_runtime()' in (old/'chatgpt_account.sh').read_text('utf8'))
    deepseek(out,voice=True,speed_runtime='account_speed_runtime()' in (old/'deepseek_account.sh').read_text('utf8'))
    subprocess.run([sys.executable,str(ROOT/'runtime/doubao/build_deploy.py'),'--key-script',str(old/'doubao_watch.sh'),
                    '--settings-script',str(old/'doubao_watch.sh'),'--output',str(out/'doubao_watch.sh')],check=True)
    xz=(old/'xz_watch.sh').read_text('utf8')
    xz=xz.replace('wc -c < "$LOG" 2>/dev/null','wc -c 2>/dev/null < "$LOG"')
    (out/'xz_watch.sh').write_text(integrate(xz,'xiaozhi'),encoding='utf8',newline='\n')
    shutil.copyfile(old/'door_open.sh',out/'door_open.sh')
    for path in out.glob('*.sh'):
        subprocess.run(['sh','-n',str(path)],check=True)
        assert b'\r' not in path.read_bytes()
    print(json.dumps({'scripts':sorted(p.name for p in out.glob('*.sh')),'door_unchanged':(out/'door_open.sh').read_bytes()==(old/'door_open.sh').read_bytes()}))

if __name__=='__main__':main()
