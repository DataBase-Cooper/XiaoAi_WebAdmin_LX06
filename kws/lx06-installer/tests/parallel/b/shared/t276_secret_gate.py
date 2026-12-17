"""Read-only added-byte scan using the unchanged runner secret expression.

Never stages, prints matching source text, or reads private runtime inputs.
"""
import argparse
import hashlib
from pathlib import Path
import re
import subprocess

p=argparse.ArgumentParser()
p.add_argument('--root',type=Path,required=True)
a=p.parse_args()
base='612704623455d781945062aca553b5c7eec082f4'
pattern=re.compile(r'''(gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|sk-[A-Za-z0-9_-]{20,}|AKIA[0-9A-Z]{16}|xox[abprs]-[A-Za-z0-9-]{10,}|-----BEGIN [A-Z ]*PRIVATE KEY-----|(pass(word|wd)?|secret|api[_-]?key|access[_-]?token|auth[_-]?token)["']?\s*[:=]\s*["'][^"'\s]{8,})''', re.IGNORECASE)
def git(*args):return subprocess.check_output(['git','-C',str(a.root),*args])
hits=[];files=set();file='';line_number=0
for line in git('diff','--no-ext-diff','--no-color','-U0',base,'--').decode('utf-8').splitlines():
    if line.startswith('+++ b/'):
        file=line[6:];files.add(file)
    elif line.startswith('@@'):
        line_number=int(re.search(r'\+(\d+)',line)[1])-1
    elif line.startswith('+') and not line.startswith('+++'):
        line_number+=1
        if pattern.search(line):hits.append((file,line_number))
for raw in git('ls-files','--others','--exclude-standard','-z').split(b'\0'):
    if not raw:continue
    name=raw.decode('utf-8')
    if name.startswith('_input/') or '__pycache__' in name or name.endswith('.pyc'):continue
    path=a.root/name
    if not path.is_file():continue
    files.add(name)
    for n,line in enumerate(path.read_text(encoding='utf-8',errors='replace').splitlines(),1):
        if pattern.search(line):hits.append((name,n))
print('base_head='+base)
print('expression_sha256='+hashlib.sha256(pattern.pattern.encode()).hexdigest())
print('case_insensitive=true')
print('files_scanned='+str(len(files)))
for name,n in hits:print('REFUSED '+name+':'+str(n))
print('SECRET '+('FAIL' if hits else 'OK')+' hits='+str(len(hits)))
raise SystemExit(1 if hits else 0)
