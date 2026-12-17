"""Pack the tested ARM binary into a user-installed Web88 script."""
from pathlib import Path
import gzip, hashlib, sys, textwrap, subprocess
def pack(folder):
    data=(folder/'memory').read_bytes()
    if data[:4]!=b'\x7fELF' or data[18:20]!=b'\x28\x00' or b'/data/lx06/assistant/memory.db\x00' not in data:
        raise ValueError("expected production ARM engine")
    src=Path(__file__).with_name("memory_mcp.sh.in").read_text()
    out=folder/'memory_mcp.sh'
    encoded=''.join('\\%03o'%b for b in gzip.compress(data,mtime=0))
    out.write_bytes((src.replace('@DIGEST@',hashlib.sha256(data).hexdigest())+
        ''.join('# payload '+line+'\n' for line in textwrap.wrap(encoded,512))).encode())
    subprocess.run(['sh','-n',out],check=True)
if __name__=='__main__':
    pack(Path(sys.argv[1]))
