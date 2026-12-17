"""Build a local Web88 test set from an already verified script directory."""
from pathlib import Path
import base64,gzip,sys,hashlib,re,subprocess
from pack import pack
adapter=Path(__file__).resolve().parent.parent/'model-adapter'
sys.path.insert(0,str(adapter))
from apply_account_mcps import MCP_BEGIN,MCP_END,MCP_SH

def rebuild(src,binpath,is_xz):
    tag,filename,var=('LX06-XZ-CLIENT-GZIP','xz_client','XZ_CLIENT_SHA256') if is_xz else ('LX06-GZIP','client','CLIENT_SHA')
    suffix='' if is_xz else ' client'
    before,sep,rest=src.partition('# '+tag+'-BEGIN'+suffix+'\n')
    old,end,after=rest.partition('# '+tag+'-END'+suffix+'\n')
    assert sep and end
    sha=re.search("^"+var+"='([a-f0-9]{64})'",before,re.M)[1]
    original=gzip.decompress(bytes(int(x,8) for x in re.findall(r'\\([0-3][0-7][0-7])',old)))
    assert hashlib.sha256(original).hexdigest()==sha
    binary=binpath.read_bytes()
    assert b'self.memory.route' in binary or b'self_memory_route' in binary
    before=before.replace(sha,hashlib.sha256(binary).hexdigest())
    data=gzip.compress(binary,mtime=0)
    body=''.join("printf '"+''.join('\\%03o'%x for x in data[i:i+128])+"' >> \"$WORK/"+filename+".gz\"\n" for i in range(0,len(data),128))
    return before+sep+body+end+after

def run(base,out,xz,db):
    pack(out)
    for name in ('chatgpt_account','deepseek_account','grok_account','doubao_watch','xz_watch','mijia_mcp'):
        filename=name+'.sh'
        s=(base/filename).read_text()
        if name.endswith('_account'):
            s=s[:s.index(MCP_BEGIN)+len(MCP_BEGIN)]+'\n'+MCP_SH+'\n'+s[s.index(MCP_END):]
        elif name=='mijia_mcp':
            m=(adapter/filename).read_text()
            part=m[m.index('    --memory-room-light)'):m.index('    --clock-match)')]
            start=min(s.index(token) for token in ('    --memory-room-light)', '    --memory-action)', '    --clock-match)') if token in s)
            s=s[:start]+part+s[s.index('    --clock-match)'):]
            assert '--memory-action)' in s
        else:
            s=rebuild(s,xz if name=='xz_watch' else db,name=='xz_watch')
        s=re.sub('^# LX06-SCRIPT-VERSION: .*$', '# LX06-SCRIPT-VERSION: V20261218-sh165',s,flags=re.M)
        (out/filename).write_bytes(s.encode())
    for f in out.glob('*.sh'):
        subprocess.run(['sh','-n',f],check=True)
        print(f.name,f.stat().st_size,hashlib.sha256(f.read_bytes()).hexdigest()[:12])
if __name__=='__main__':run(*map(Path,sys.argv[1:]))
