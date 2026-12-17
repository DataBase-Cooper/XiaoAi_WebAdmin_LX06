"""Validate the final private script through the real settings helper, no shell execution."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT=Path(__file__).resolve().parents[1]
script=Path(sys.argv[1]).resolve()
with tempfile.TemporaryDirectory() as td:
    directory=Path(td); binary=directory/'settings'; store=directory/'store'
    local=directory/'xz_watch.sh'; local.write_bytes(script.read_bytes());local.chmod(0o600)
    subprocess.run(['gcc','-O2',f'-DLX06_SETTINGS_DIR="{store}"',str(ROOT/'runtime/model-adapter/script-settings.c'),'-o',str(binary)],check=True)
    def call(action,values=None):
        args=[str(binary),action,str(local)]
        if action=='run':args+=['/usr/bin/python3','-c','import os;print(os.environ["XZ_INPUT_GAIN"])']
        data=None if values is None else json.dumps(dict(name=local.name,action='save',values=values),ensure_ascii=False)
        result=subprocess.run(args,input=data,text=True,capture_output=True,check=True)
        return result.stdout
    values=json.loads(call('show'))['values'];values['XZ_ACCESS_TOKEN']=''
    for preset in ['无增益','低增益','中增益','高增益']:
        values['XZ_INPUT_GAIN']=preset;call('save',values)
        assert call('run').strip()==preset
    subprocess.run(['sh','-n',str(local)],check=True)
print('Final upload script: four gain presets save/reload/exec and shell syntax OK')
