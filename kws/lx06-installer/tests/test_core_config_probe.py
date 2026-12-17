"""Execute actual configure/number on host, sanitizer and stock ARM libc2.25.

No lease, ownership bypass, audio, SDK, account files, network or device.
An intentional bad-shim negative control reproduces the old infinite loop,
bounded by the independent parser probe's own two-second process alarm.
"""
import argparse,hashlib,json,os,shutil,subprocess,tempfile,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
SECRET='DO_NOT_EMIT_private_control_words'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def run(args,**kw):return subprocess.run(list(map(str,args)),capture_output=True,text=True,timeout=8,**kw)
def cases():
    out=[('defaults','MODEL',{},0,(0,120000,300,0)),
         ('zeros','MODEL',{'MODEL_BARGE_ANY':'0','MODEL_IDLE_SECONDS':'0','MODEL_TAIL_MS':'0','MODEL_MIC_GAIN_DB':'0'},0,(0,120000,0,0)),
         ('80-120-negative-gain','MODEL',{'MODEL_IDLE_SECONDS':'80','MODEL_TAIL_MS':'120','MODEL_MIC_GAIN_DB':'-6.25'},0,(0,80000,120,-625)),
         ('fractional-positive','MODEL',{'MODEL_MIC_GAIN_DB':'0.80'},0,(0,120000,300,80)),
         ('maximums','MODEL',{'MODEL_BARGE_ANY':'1','MODEL_IDLE_SECONDS':'3600','MODEL_TAIL_MS':'5000','MODEL_MIC_GAIN_DB':'24'},0,(1,3600000,5000,2400)),
         ('minimums','MODEL',{'MODEL_IDLE_SECONDS':'1','MODEL_MIC_GAIN_DB':'-24'},0,(0,1000,300,-2400)),
         ('out-of-bounds-fallback','MODEL',{'MODEL_BARGE_ANY':'2','MODEL_IDLE_SECONDS':'3601','MODEL_TAIL_MS':'5001'},0,(0,120000,300,0)),
         ('xz-aliases','XZ',{'XZ_BARGE_ANY':'1','XZ_IDLE_TIMEOUT_MS':'0','XZ_PLAYBACK_TAIL_MUTE_MS':'80','XZ_INPUT_GAIN_DB':'-3.50'},0,(1,0,80,-350)),
         ('db-aliases','DB',{'DB_BARGE_ANY':'1','DB_IDLE_SECONDS':'120','DB_TAIL_MS':'80','DB_MIC_GAIN_DB':'12.34'},0,(1,120000,80,1234))]
    for value in ['-1','18446744073709551616','abc','','80x']:
        out.append(('invalid-integer-'+str(len(out)),'MODEL',{'MODEL_IDLE_SECONDS':value},0,(0,120000,300,0)))
    out.append(('legacy-plus-number','MODEL',{'MODEL_IDLE_SECONDS':'+80'},0,(0,80000,300,0)))
    for value in ['24.01','-24.01','NaN','inf','','abc','12.00x']:
        out.append(('invalid-gain-'+str(len(out)),'MODEL',{'MODEL_MIC_GAIN_DB':value},2,None))
    return out
def exercise(prefix):
    results=[]
    for name,profile,values,rc,expected in cases():
        env={k:v for k,v in os.environ.items() if not k.startswith(('DC_','LX06_','XZ_','DB_','MODEL_'))}
        env.update(values);env[profile+'_INTERRUPT']=SECRET;env[profile+'_GOODBYE']=SECRET
        p=run(prefix+['--profile',profile],env=env)
        assert p.returncode==rc and not p.stderr and SECRET not in p.stdout,(name,p.returncode,p.stdout,p.stderr)
        data=json.loads(p.stdout);assert data['configured']==(rc==0) and not data['timeout']
        assert all(type(v) in (int,bool) for v in data.values())
        if expected is not None:assert tuple(data[k] for k in ['barge_any','idle_ms','tail_ms','gain_centidb'])==expected,(name,data)
        results.append(dict(case=name,passed=True,exit_code=p.returncode,parse_ms=data['parse_ms']))
    return results
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output-name',required=True);a=ap.parse_args()
    out=ROOT/'build'/a.output_name;out.mkdir(exist_ok=False)
    source=[Path(__file__),ROOT/'tools/core_config_probe.c',ROOT/'tools/build_core_config_probe.py',ROOT/'runtime/dialogue-core/main.c',ROOT/'runtime/dialogue-core/build.py',ROOT/'hooks/webd/shim225.c']
    report=dict(passed=False,device_access=False,cloud_requests=False,audio=False,sources={str(p.relative_to(ROOT)):sha(p) for p in source},results={})
    def save():(out/'report.json').write_text(json.dumps(report,indent=2)+'\n')
    save();binaries={label:ROOT/'build'/('core-config-parser-'+label+'-attempt1')/'core-config-probe' for label in ('host','sanitize','arm')}
    bad_dir=ROOT/'build/core-config-parser-bad-shim-control-attempt1'
    p=run(['python3',ROOT/'tools/build_core_config_probe.py','--arm','--bad-shim-control','--output',bad_dir]);assert not p.returncode,p.stderr
    for label in ('host','sanitize'):report['results'][label]=exercise([str(binaries[label])]);save()
    with tempfile.TemporaryDirectory(prefix='dc-config-arm-') as temporary:
        tree=Path(temporary)/'root';p=run(['unsquashfs','-no-progress','-d',tree,ROOT/'build/releases/LX06Installer-V20261031.1-rc23/official-ssh/root.squashfs']);assert not p.returncode,p.stderr
        shutil.copyfile(shutil.which('qemu-arm-static'),tree/'qemu-arm-static');(tree/'qemu-arm-static').chmod(0o755)
        for origin,name in [(binaries['arm'],'probe'),(bad_dir/'core-config-probe','bad-shim-negative-control')]:shutil.copyfile(origin,tree/'tmp'/name);(tree/'tmp'/name).chmod(0o755)
        prefix=['chroot',str(tree),'/qemu-arm-static']
        report['results']['stock_arm']=exercise(prefix+['/tmp/probe']);save()
        env={k:v for k,v in os.environ.items() if not k.startswith(('DC_','LX06_','XZ_','DB_','MODEL_'))};env.update(MODEL_IDLE_SECONDS='80')
        start=time.monotonic();p=run(prefix+['/tmp/bad-shim-negative-control','--profile','MODEL'],env=env);elapsed=time.monotonic()-start
        assert p.returncode==124 and json.loads(p.stdout)==dict(configured=False,timeout=True) and not p.stderr and 1.8<elapsed<3.5,(p.returncode,p.stdout,p.stderr,elapsed)
        report['bad_shim_negative_control']=dict(expected_failure_reproduced=True,exit_code=124,elapsed_ms=round(elapsed*1000,2));save()
    report['binaries']={label:dict(sha256=sha(p),bytes=p.stat().st_size) for label,p in binaries.items()}
    report['source_unchanged']=all(sha(ROOT/p)==digest for p,digest in report['sources'].items());assert report['source_unchanged']
    report['passed']=True;save();print(json.dumps(dict(passed=True,cases_each=len(cases()),bad_shim_failure_reproduced=True,report_sha256=sha(out/'report.json'))))
if __name__=='__main__':main()
