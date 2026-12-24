#!/usr/bin/env python3
"""Generate only v1.23.4-test.4 from the immutable #482 tree; no network."""
import argparse,base64,hashlib,json,pathlib,re,subprocess,sys,tempfile

PIN_TREE='140c94a9f834bfa923f0ec1f73765c94224a5bf8624ae26f9661f27b3f55a721'
PIN_MODULE='c217961b435a07d8c1d0f361fd2044c6020aa63e92bbd5c612a5550a2259c860'
D=pathlib.Path(__file__).resolve().parent
def h(b):return hashlib.sha256(b).hexdigest()
def scan(root):return {p.relative_to(root).as_posix():h(p.read_bytes()) for p in root.rglob('*') if p.is_file()}
def tree(o):return h(json.dumps(o,sort_keys=True,ensure_ascii=False,separators=(',',':')).encode())
def require(b,reason):
    if not b:raise ValueError(reason)
def replace(s,old,new,n=None):
    found=s.count(old)
    require(found>0 and (n is None or found==n), ('anchor count',old[:120],found,n))
    return s.replace(old,new)

def build(root,source,work,expect=None):
    before=scan(root);require(len(before)==631 and tree(before)==PIN_TREE,'#482 exact tree required')
    p=root/'test-photoquality';manifest_path=p/'version-v118-test.json';m=json.loads(manifest_path.read_bytes());v=dict(m)
    old=m['testRuntime'];require(m['version']=='1.23.4-test.3' and m['rulesVersion']=='v1.18.4-20261223-r17' and old['sha256']==PIN_MODULE,'old manifest mismatch')
    require(old['file']=='field-evidence-v1234-test1-c217961b435a07d8.js','old runtime filename mismatch')
    oldmodule=p/'experiment'/old['file'];require(h(oldmodule.read_bytes())==PIN_MODULE and oldmodule.stat().st_size==old['bytes'],'old module bytes mismatch')
    temp=work/'candidate.mjs';work.mkdir(parents=True,exist_ok=True)
    subprocess.run([sys.executable,'-I',str(source/'compile.py'),str(oldmodule),str(temp)],check=True)
    b=temp.read_bytes();sha=h(b)
    require(sha!=PIN_MODULE and (expect is None or sha==expect),'candidate module mismatch')
    subprocess.run(['node','--check',str(temp)],check=True)
    name=f'field-evidence-v1234-test1-{sha[:16]}.js';sri='sha256-'+base64.b64encode(bytes.fromhex(sha)).decode()
    v['version']='1.23.4-test.4'
    v['releaseRevision']=f'v1234-field-evidence-test4-r1-{sha[:12]}'
    v['shellRevision']=f'v1234-field-evidence-test4-shell-r1-{sha[:12]}'
    v['testRuntime']={'file':name,'sha256':sha,'bytes':len(b),'sri':sri}
    common=[(m['version'],v['version']),(m['releaseRevision'],v['releaseRevision']),(m['shellRevision'],v['shellRevision']),(old['file'],name),(old['sha256'],sha),(str(old['bytes']),str(len(b))),(old['sri'],sri)]
    def patch(f,counts):
        s=(p/f).read_text()
        for (a,c),n in zip(common,counts):
            if n==0:require(s.count(a)==0,('unexpected anchor',f,a))
            else:s=replace(s,a,c,n)
        return s
    index=patch('index.html',[2,1,2,1,1,1,1])
    core=patch('core.html',[1,0,5,1,0,0,1])
    cb=core.encode()
    sw=patch('coi-serviceworker.js',[1,1,1,1,1,1,0])
    # Core pins must follow the actual new HTML, never the previous shell.
    prevcb=(p/'core.html').read_bytes()
    sw=replace(sw,'const BOUND_CORE_BYTES='+str(len(prevcb))+';','const BOUND_CORE_BYTES='+str(len(cb))+';',1)
    sw=replace(sw,'const BOUND_CORE_SHA="'+h(prevcb)+'";','const BOUND_CORE_SHA="'+h(cb)+'";',1)
    # Sanity check the inline manifest is exactly the JSON version served by the updater.
    inline=re.search(r'^const current=(.*);$',index,re.M)
    require(inline and json.loads(inline.group(1))==v,'inline manifest mismatch')
    newmodule=p/'experiment'/name;require(not newmodule.exists(),'duplicate candidate module')
    newmodule.write_bytes(b)
    (p/'index.html').write_text(index);(p/'core.html').write_bytes(cb);(p/'coi-serviceworker.js').write_text(sw);manifest_path.write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n')
    subprocess.run(['node','--check',str(p/'coi-serviceworker.js')],check=True)
    after=scan(root);changed={k for k in set(before)|set(after) if before.get(k)!=after.get(k)}
    wanted={'test-photoquality/'+x for x in ('index.html','core.html','coi-serviceworker.js','version-v118-test.json','experiment/'+name)}
    require(changed==wanted and len(after)==632 and set(before)<=set(after),'out-of-scope tree change')
    return {'baseCommit':'a0500d7fc12895a51a0048875948149bb458a40c','rootTreeBefore':tree(before),'rootTreeAfter':tree(after),'fileCount':len(after),'unchangedFiles':len(set(before)-changed),'retired':[],'changed':{k:after[k] for k in sorted(changed)},'runtime':v['testRuntime'],'rulesUnchanged':v['rulesSha256'],'allFiles':after}

if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--root',type=pathlib.Path,required=True);a.add_argument('--source',type=pathlib.Path,default=D);a.add_argument('--work',type=pathlib.Path,required=True);a.add_argument('--expect');v=a.parse_args()
    receipt=build(v.root,v.source,v.work,v.expect)
    (v.work/'receipt.json').write_text(json.dumps(receipt,ensure_ascii=False,indent=2)+'\n')
    print('PASS exact baseline and only 5 test paths changed:',receipt['rootTreeAfter'],receipt['runtime'])
