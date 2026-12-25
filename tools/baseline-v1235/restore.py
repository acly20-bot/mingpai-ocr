"""Restore accepted Pages bytes from immutable Git, never from mutable Pages or the Actions artifact store.
Input: an empty/new staging path and the v1.23.3 frozen source checkout. No network access in this tool.
production = #490 exact; rollback = v1.23.4 formal while preserving U1 test (#489);
full-v1234 = original #486 for disaster recovery. Use Python without -O.
"""
import argparse, hashlib, json, lzma, subprocess, sys
from pathlib import Path, PurePosixPath
HERE = Path(__file__).resolve().parent
TOOLS = HERE.parent
K = {'index.html','core.html','coi-serviceworker.js','version-v118-test.json'}
def need(ok, msg):
    if not ok: raise ValueError(msg)
def h(b): return hashlib.sha256(b).hexdigest()
def scan(d):
    return {p.relative_to(d).as_posix():h(p.read_bytes()) for p in d.rglob('*') if p.is_file()}
def digest(d): return h(json.dumps(d, ensure_ascii=False, sort_keys=True, separators=(',',':')).encode())
def check(d,count,pin):
    v=scan(d)
    need(len(v)==count and digest(v)==pin,'Unexpected output: %s files, tree %s'%(len(v),digest(v)))
    return v
def main():
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument('--frozen',type=Path,required=True)
    a.add_argument('--output',type=Path,required=True)
    a.add_argument('--mode',choices=['production','rollback','full-v1234'],default='production')
    v=a.parse_args();f=v.frozen.resolve();o=v.output.resolve()
    m=json.loads((HERE/'manifest.json').read_text())
    need(not o.exists(),'Use a NEW directory; never replace in place')
    subprocess.run([sys.executable,'-I',str(f/'baseline-v1233/restore.py'),'--output',str(o)],check=True)
    old=check(o,626,m['baseTree'])
    # Preserve the separately maintained r17 source; an unreviewed rules change must fail, never be silently shadowed by a frozen shell.
    rules=TOOLS/'recognition-rules'
    subprocess.run([sys.executable,'-I',str(rules/'apply_rules.py'),'--root',str(o),'--rules',str(rules/'r17.delta.json'),'--sha256','98521f913a5dad02dbec28b392c0541105552f74f94fe992078b32b3ad2fc7da'],check=True)
    intermediate=check(o,628,'ff9dd1e9adf8a602c7aba961902293780d54398a069b7331a2f8ab88f5443ed1')
    for lane in ('','test-photoquality/'):
        name=lane+'recognition-rules-v1184-r17.json'
        need(intermediate[name]==m['archive']['members'][name]['sha256'],'Frozen data does not match maintained rules')
    s=m['archive'];w=(HERE/'accepted486.overlay.xz').read_bytes()
    need(len(w)==s['packedBytes'] and h(w)==s['sha256'],'Damaged archive')
    raw=lzma.decompress(w,format=lzma.FORMAT_XZ,memlimit=128<<20)
    need(len(raw)==s['unpackedBytes'] and len(s['members'])==14,'Bad archive dimensions')
    covered=set()
    for k,item in s['members'].items():
        p=PurePosixPath(k)
        need(not p.is_absolute() and '..' not in p.parts and p.as_posix()==k,'Invalid archive path')
        start,n=item['slice'];need(0<=start<start+n<=len(raw),'Invalid slice')
        data=raw[start:start+n];need(h(data)==item['sha256'],'Pinned file failed: '+k)
        (o/p).parent.mkdir(parents=True,exist_ok=True);(o/p).write_bytes(data);covered.add((start,n))
    pos=0
    for start,n in sorted(covered):need(start==pos,'Unaccounted archive bytes');pos+=n
    need(pos==len(raw),'Surplus archive bytes')
    prev=check(o,632,m['source486']['tree'])
    need(not old.keys()-prev.keys() and {k for k in prev if prev[k]!=old.get(k)}==set(s['members']),'Wrong #486 delta')
    if v.mode!='full-v1234':
        source=TOOLS/'cpu-u1/release/test-photoquality'
        need(set(m['testU1'])==K,'Unexpected U1 shell members')
        for k in sorted(K):
            data=(source/k).read_bytes();need(h(data)==m['testU1'][k],'Unexpected U1 '+k);(o/'test-photoquality'/k).write_bytes(data)
        before=check(o,632,m['rollbackTree'])
        need({k for k in before if before[k]!=prev[k]}=={'test-photoquality/'+k for k in K},'Rollback changed more than the test shells')
        if v.mode=='production':
            subprocess.run([sys.executable,'-I',str(TOOLS/'formal-v1235/promote.py'),str(o)],check=True)
            after=check(o,632,m['source490']['tree'])
            need({k for k in after if after[k]!=before[k]}==K,'Unexpected promotion changes')
    goal={'production':m['source490']['tree'],'rollback':m['rollbackTree'],'full-v1234':m['source486']['tree']}[v.mode]
    print('VERIFIED',v.mode,'632',goal)
if __name__=='__main__':main()
