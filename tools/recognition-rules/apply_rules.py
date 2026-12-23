#!/usr/bin/env python3
"""Bind a separately released rules package to the immutable verified v1.23.3 site."""
import argparse, hashlib, json, re
from pathlib import Path
OLD='recognition-rules-v1184-r16.json'
NEW='recognition-rules-v1184-r17.json'
OLD_VERSION='v1.18.4-20261214-r16'
NEW_VERSION='v1.18.4-20261223-r17'
OLD_SHA='5615fac1d40170566c734b0aeeade88f51e2449e37c5325eecfd8831614d9fb7'
TREE='1f9b38630544a5a6934cd2c3f1c14f3ef42a18ee7a8798bc2fa56f8e07638747'
H=lambda b:hashlib.sha256(b).hexdigest()
def need(v,msg):
 if not v:raise ValueError(msg)
def scan(root):return {p.relative_to(root).as_posix():H(p.read_bytes()) for p in root.rglob('*') if p.is_file()}
def digest(x):return H(json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode())
def apply(root,payload,expected):
 before=scan(root)
 need(len(before)==626 and digest(before)==TREE,'Input does not match #478')
 old_bytes=(root/OLD).read_bytes()
 delta=json.loads(payload.read_bytes())
 need(set(delta)=={'baseRulesSha256','metadata','addRules'} and delta['baseRulesSha256']==H(old_bytes)==OLD_SHA,'Delta base mismatch')
 base=json.loads(old_bytes); meta=delta['metadata']; add=delta['addRules']
 need(set(meta)=={'rulesVersion','updatedAt','description','supersedes'} and isinstance(add,list) and len(add)==2,'Unexpected r17 delta shape')
 base.update(meta);base['rules']=base['rules']+add
 raw=(json.dumps(base,ensure_ascii=False,indent=2)+'\n').encode();sha=H(raw)
 need(re.fullmatch('[a-f0-9]{64}',expected) and sha==expected,'Rules payload hash mismatch')
 new=json.loads(raw); old=json.loads((root/OLD).read_bytes())
 need(new['schemaVersion']==old['schemaVersion']==1 and new['rulesVersion']==NEW_VERSION,'Rules schema/version mismatch')
 need(H((root/OLD).read_bytes())==OLD_SHA and before['test-photoquality/'+OLD]==OLD_SHA,'r16 payload mismatch')
 ids=[r['id'] for r in new['rules']];need(len(ids)==len(set(ids)),'Duplicate rule id')
 for lane in ('','test-photoquality/'):
  base=root/lane
  vpath=base/'version-v118-test.json'; v=json.loads(vpath.read_bytes())
  need(v['version']==('1.23.3-test.2' if lane else '1.23.3'),'App version changed')
  need(v['rules']==OLD and v['rulesVersion']==OLD_VERSION and v['rulesSha256']==OLD_SHA,'Old manifest mismatch')
  release=v['releaseRevision']; shell=v['shellRevision']
  newrel=release+'-rules-r17'; newshell=shell+'-rules-r17'
  replacements={OLD:NEW,OLD_SHA:sha,OLD_VERSION:NEW_VERSION,shell:newshell,'"'+release+'"':'"'+newrel+'"','mingpai-shell-'+release:'mingpai-shell-'+newrel}
  def replace(s):
   # One pass: newly inserted release revision strings may have old prefixes.
   pattern='|'.join(re.escape(k) for k in sorted(replacements,key=len,reverse=True))
   return re.sub(pattern,lambda m:replacements[m[0]],s)
  old_v=vpath.read_text(); new_v=replace(old_v)
  v2=json.loads(new_v)
  for k in v:
   if k not in ('rules','rulesVersion','rulesSha256','releaseRevision','shellRevision'):need(v2[k]==v[k],'Unrelated manifest field changed: '+k)
  ip=base/'index.html'; core=base/'core.html'; sw=base/'coi-serviceworker.js'
  ni=replace(ip.read_text()); nc=replace(core.read_text()); ns=replace(sw.read_text())
  corebytes=nc.encode(); h=H(corebytes)
  ns,n=re.subn(r'const BOUND_CORE_BYTES=\d+;',f'const BOUND_CORE_BYTES={len(corebytes)};',ns);need(n==1,'Invalid core length pin')
  ns,n=re.subn(r'const BOUND_CORE_SHA="[a-f0-9]{64}";',f'const BOUND_CORE_SHA="{h}";',ns);need(n==1,'Invalid core SHA pin')
  embedded=re.search(r'const current=(\{[^\n]+\});',ni)
  need(embedded is not None and json.loads(embedded[1])==v2,'Embedded manifest mismatch')
  need(NEW in nc and sha in nc and NEW_VERSION in nc and f'BOUND_CORE_REV="{newshell}"' in ns and NEW in ns,'Binding missing')
  need(f'data-src="./core.html?field=v12&rev={newshell}"' in ni and f'const SHELL_CACHE="mingpai-shell-{newrel}"' in ns,'Invalid shell scope')
  for path,b in [(vpath,new_v.encode()),(ip,ni.encode()),(core,corebytes),(sw,ns.encode()),(base/NEW,raw)]:path.write_bytes(b)
  print('PASS scope',lane or 'formal',v2['version'],v2['rulesVersion'],h)
 after=scan(root)
 wanted={lane+n for lane in ('','test-photoquality/') for n in ('index.html','core.html','coi-serviceworker.js','version-v118-test.json',NEW)}
 actual={n for n in set(before)|set(after) if before.get(n)!=after.get(n)}
 need(len(after)==628 and actual==wanted,'Changed outside approved 8 files + two additive JSONs')
 print('PASS 628-file result, all other assets identical; root/test r16 retained; tree',digest(after))
 return after
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--root',type=Path,required=True);a.add_argument('--rules',type=Path,required=True);a.add_argument('--sha256',required=True);a.add_argument('--manifest',type=Path);v=a.parse_args();after=apply(v.root,v.rules,v.sha256)
 if v.manifest:v.manifest.write_text(json.dumps(after,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
