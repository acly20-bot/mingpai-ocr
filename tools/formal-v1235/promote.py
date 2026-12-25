"""Promote the accepted U1 runtime: only root index/core/SW/manifest, no new JS/model.
CI: python tools/formal-v1235/promote.py BUILT_SITE; partial mode is for isolated tests only."""
import base64,hashlib,json,re,subprocess,sys
from pathlib import Path
H=lambda b:hashlib.sha256(b).hexdigest()
def scan(p):return {x.relative_to(p).as_posix():H(x.read_bytes()) for x in p.rglob('*') if x.is_file()}
def tree(d):return H(json.dumps(d,sort_keys=True,ensure_ascii=False,separators=(',',':')).encode())
OLD={'index.html':'efbb65774def2d723aaeb6e067bd5d328a57c8e76ead49cdd85ea31548460852','core.html':'536196721e024775650cc02133061fefa3cbc75437130782565e18fced02163e','coi-serviceworker.js':'045865b6b7c9666a9d6ad6d1f169e674c72b60eab2c3b7977878bdbe0b25645b','version-v118-test.json':'af6e8970023c2a91f0a90cf881159468716644e80749e62388920e7f640497fb'}
TEST={'index.html':'a19a391917fa49611f346fe602d2dabc18645c199e4c3bf58c640aac8ec1ead3','core.html':'2e825797a38653b767ef97fff8f84ff2d1e983d034b3beb3d808b2e08cbfa234','coi-serviceworker.js':'66ee7d2717242d0530f6fc4089e8d7fbface25b34cc0081130359cea67fff91d','version-v118-test.json':'dd3d5ff8d55597ceef333512ce04f2613aa0aaaed5f6ea33ce1b0a50ac487295'}
PRE='2bb59fdb6fdcb32d1437b36df462416c0d2906775c4a1fba2dd9f16b32b4bd53'
SRI='faacdf8e513d35cc672974c3e09175f981d03f6152587787525de36355c58d42'
WIRE='200eef9112f43b4ca918df116c824175dff77dbef7e5d97f21b2623f3f3247ac'
release='v1235-universal-formal-r1-rules-r17'
shell='v1235-universal-formal-shell-r1-rules-r17'
new='1.23.5'
def one(s,old,new):
 if s.count(old)!=1:raise ValueError(('not exactly one',old[:80],s.count(old)))
 return s.replace(old,new,1)
def main():
 assert len(sys.argv) in (2,3) and (len(sys.argv)==2 or sys.argv[2]=='--preview')
 p=Path(sys.argv[1]);pre=scan(p);partial=len(sys.argv)==3
 if not partial:assert len(pre)==632 and tree(pre)==PRE,('unexpected #489 tree',len(pre),tree(pre))
 assert all(pre[k]==v for k,v in OLD.items()) and all(pre['test-photoquality/'+k]==v for k,v in TEST.items())
 m0=json.loads((p/'version-v118-test.json').read_text());m=json.loads((p/'test-photoquality/version-v118-test.json').read_text())
 assert m['runtimeSha256']==SRI and m['transportSha256']==WIRE and m['transportBytes']==3611536 and m['rulesSha256']==m0['rulesSha256']=='98521f913a5dad02dbec28b392c0541105552f74f94fe992078b32b3ad2fc7da' and m['ortTransport']==m0['ortTransport']
 m.update(version=new,releaseRevision=release,shellRevision=shell,publishedAt='2026-12-25')
 s=(p/'index.html').read_text();s=one(s,re.search(r'^const current=.*;$',s,re.M).group(0),'const current='+json.dumps(m,ensure_ascii=False,separators=(',',':'))+';');s=one(s,'v1.23.4 正式版','v'+new+' 正式版');s=one(s,m0['shellRevision'],shell);(p/'index.html').write_text(s)
 # Existing formal shell has the approved hidden diagnostics and automatic rotation toggle.
 # Replace only integrity, pinned resource names, shell revision, and version display.
 s=(p/'core.html').read_text();assert 'mp-formal-hide-test-diagnostics' in s and 'mp-unified-status' not in s and 'mpUnifiedReadout' not in s
 for k in ('mainJs','fallbackMainJs','shellRevision'):
  assert m0[k] in s;s=s.replace(m0[k],m[k])
 s=one(s,base64.b64encode(bytes.fromhex(m0['runtimeSha256'])).decode(),base64.b64encode(bytes.fromhex(SRI)).decode())
 s=one(s,'版本：v1.23.4 正式版','版本：v'+new+' 正式版');(p/'core.html').write_text(s)
 # Use the U1 service worker as actually accepted; reapply the production's exclusion for sibling scopes.
 t=p/'test-photoquality';s=(t/'coi-serviceworker.js').read_text()
 s=one(s,'const APP_VERSION="1.23.4-test.5-u1";',f'const APP_VERSION="{new}";');s=one(s,'mingpai-shell-v1234-cpu-u1-r1-faacdf8e513d','mingpai-shell-'+release);s=one(s,'v1234-cpu-u1-shell-r1-faacdf8e513d',shell)
 s=one(s,'const scopeUrl=new URL(self.registration.scope);','const scopeUrl=new URL(self.registration.scope);\nconst siblingScopes=["test-photoquality","quiz"].map(part=>new URL("./"+part+"/",scopeUrl).pathname);')
 s=one(s,'  const req=e.request,url=new URL(req.url);','  const req=e.request,url=new URL(req.url);\n  if(url.origin===scopeUrl.origin&&siblingScopes.some(prefix=>url.pathname===prefix.slice(0,-1)||url.pathname.startsWith(prefix)))return;')
 b=(p/'core.html').read_bytes();s=one(s,'const BOUND_CORE_BYTES=67722;',f'const BOUND_CORE_BYTES={len(b)};')
 s=one(s,TEST['core.html'],H(b));(p/'coi-serviceworker.js').write_text(s)
 subprocess.run(['node','--check',str(p/'coi-serviceworker.js')],check=True)
 (p/'version-v118-test.json').write_text(json.dumps(m,ensure_ascii=False,indent=2)+'\n')
 post=scan(p);changed={k:post[k] for k in sorted(pre) if pre[k]!=post[k]}
 assert set(pre)==set(post) and set(changed)==set(OLD) and all(post['test-photoquality/'+k]==v for k,v in TEST.items())
 print(json.dumps(dict(mode='partial' if partial else 'full',inputTree=tree(pre),outputTree=tree(post),changed=changed,unchanged=len(post)-len(changed),files=len(post),runtimeSha256=SRI,rulesSha256=m['rulesSha256'])))
if __name__=='__main__':main()
