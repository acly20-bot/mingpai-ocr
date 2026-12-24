import argparse, base64, hashlib, json, pathlib, re, subprocess, sys
D=pathlib.Path(__file__).resolve().parent
h=lambda b:hashlib.sha256(b).hexdigest()
OLD_JS='031bcd5b564a8da3644820406e3e664f70cad090e6fa76e698c8335eb253c9fb'
OLD_TREE='ff9dd1e9adf8a602c7aba961902293780d54398a069b7331a2f8ab88f5443ed1'
def scan(root):return {p.relative_to(root).as_posix():h(p.read_bytes()) for p in root.rglob('*') if p.is_file()}
def tree(o):return h(json.dumps(o,sort_keys=True,ensure_ascii=False,separators=(',',':')).encode())
def require(ok,msg):
 if not ok:raise ValueError(msg)
def sub(s,a,b):
 require(s.count(a)==1,'anchor '+a[:100]+' count '+str(s.count(a))); return s.replace(a,b,1)
def apply(root, baseline, source, work, previous):
 before=scan(root);require(len(before)==628 and tree(before)==OLD_TREE,'#479 exact tree required')
 require(h(baseline.read_bytes())==OLD_JS,'original runtime hash')
 subprocess.run([sys.executable,str(source/'instrument.py'),'--input',str(baseline.resolve()),'--output',str(work/'test-body.js')],check=True)
 b=(source/'engine.js').read_bytes()+b'\n;\n'+(work/'test-body.js').read_bytes()+b'\n;\n'+(source/'ui.js').read_bytes()+b'\n'
 digest=h(b); name='field-evidence-v1234-test1-'+digest[:16]+'.js'; path='./experiment/'+name;sri='sha256-'+base64.b64encode(bytes.fromhex(digest)).decode()
 p=root/'test-photoquality';vpath=p/'version-v118-test.json';old=json.loads(vpath.read_bytes());v=dict(old)
 require(old['version']=='1.23.3-test.2' and old['runtimeSha256']==OLD_JS and old['rulesVersion']=='v1.18.4-20261223-r17','wrong manifest')
 oldrev=old['shellRevision'];oldrelease=old['releaseRevision'];rev='v1234-field-evidence-test2-shell-r1-'+digest[:12];release='v1234-field-evidence-test2-r1-'+digest[:12]
 v.update(version='1.23.4-test.2', publishedAt='2026-12-24', releaseRevision=release,shellRevision=rev,testRuntime={'file':name,'sha256':digest,'bytes':len(b),'sri':sri})
 compact=lambda x:json.dumps(x,ensure_ascii=False,separators=(',',':'))
 index=(p/'index.html').read_text(); index=sub(index,'const current='+compact(old)+';','const current='+compact(v)+';').replace(oldrev,rev).replace('v1.23.3-test.2 上下页码跳转测试','v1.23.4-test.2 字段证据辅助测试')
 # Existing updater keeps original base contract, plus checks this release's explicitly declared supplemental module (local only).
 index=sub(index,'async function verifyRuntime(m){','''async function verifyRuntime(m){
 if(m.testRuntime){
  const t=m.testRuntime;
  if(!safeName(t.file)||!/^field-evidence-v1234-test[0-9]+-[a-f0-9]{16}\\.js$/.test(t.file)||!hashPattern.test(t.sha256)||!Number.isSafeInteger(t.bytes)||t.bytes<1||t.bytes>20000000)throw Error('测试资源配置无效');
  const u=new URL('./experiment/'+t.file,location.href),r=await get(u.href,90000),bytes=await r.arrayBuffer();
  if(bytes.byteLength!==t.bytes||await digest(bytes)!==t.sha256)throw Error('测试模块校验不一致');
 }
''')
 core=(p/'core.html').read_text().replace(oldrev,rev).replace('1.23.3-test.2','1.23.4-test.2')
 # Keep base name as traceable manifest anchor; do not try old uninstrumented code silently.
 core=sub(core,"  const MAIN='./runtime/"+old['mainJs']+"?v="+rev+"';","  // Base runtime verified at build: "+old['mainJs']+" sha256 "+OLD_JS+"\n  const MAIN="+repr(path)+";")
 for key in ('MAIN_DIRECT','MAIN_ORIGINAL','MAIN_ORIGINAL_DIRECT'):
  core,n=re.subn(r"  const "+key+r"='[^'\n]+';","  const "+key+"=MAIN;",core,count=1);require(n==1,key)
 core=sub(core,"  const MAIN_INTEGRITY='sha256-AxvNW1ZKjaNkSCBAbj5mT3DK0JDm+nbmmMgzXrJTyfs='; // hash of decoded JS; both entries have identical app bytes","  const MAIN_INTEGRITY='"+sri+"'; // generated, independently pinned test-only module")
 start=core.index('      const sources=currentWorker?')
 end=core.index('      const attach=',start)
 core=core[:start]+'''      const sources=[MAIN,MAIN+'?retry=1'];
'''+core[end:]
 # New module independent of old proxy handling; install precache verifies local file separately.
 cb=core.encode()
 sw=(p/'coi-serviceworker.js').read_text().replace(oldrev,rev).replace(oldrelease,release).replace('const APP_VERSION="1.23.3-test.2"','const APP_VERSION="1.23.4-test.2"')
 for k,val in [('BOUND_CORE_BYTES',str(len(cb))),('BOUND_CORE_SHA','"'+h(cb)+'"')]:
  sw,n=re.subn('const '+k+r'=[^;]+;','const '+k+'='+val+';',sw,count=1);require(n==1,k)
 block='''const TEST_MODULE_URL=new URL('''+json.dumps(path)+''',scopeUrl).href;
const TEST_MODULE_SHA="'''+digest+'''";
const TEST_MODULE_BYTES='''+str(len(b))+''';
async function validateTestModule(res){
  if(!res?.ok||!/^(?:application|text)\\/javascript(?:;|$)/i.test(res.headers.get("Content-Type")||""))return null;
  const bytes=await res.arrayBuffer();
  if(bytes.byteLength!==TEST_MODULE_BYTES)return null;
  const hex=Array.from(new Uint8Array(await crypto.subtle.digest("SHA-256",bytes)),v=>v.toString(16).padStart(2,"0")).join("");
  if(hex!==TEST_MODULE_SHA)return null;
  return isolate(new Response(bytes,{headers:{"Content-Type":"application/javascript; charset=utf-8","Cross-Origin-Resource-Policy":"same-origin"}}));
}
async function loadTestModule(req){
  const cache=await caches.open(SHELL_CACHE);
  try{const hit=await validateTestModule(await cache.match(TEST_MODULE_URL));if(hit)return hit;}catch{}
  try{const fresh=await validateTestModule(await fetch(req,{cache:"no-store"}));if(fresh){await cache.put(TEST_MODULE_URL,fresh.clone());return fresh;}}catch{}
  return isolate(new Response("测试资源不一致，请联网后重试。",{status:502,headers:{"Content-Type":"text/plain; charset=utf-8"}}));
}
'''
 sw=sub(sw,'self.addEventListener("install",',block+'\nself.addEventListener("install",')
 sw=sub(sw,'  await self.skipWaiting();','  await loadTestModule(new Request(TEST_MODULE_URL));\n  await self.skipWaiting();')
 sw=sub(sw,'  if(req.cache==="only-if-cached"','  if(req.method==="GET"&&url.origin===scopeUrl.origin&&url.pathname===new URL(TEST_MODULE_URL).pathname){e.respondWith(loadTestModule(req));return;}\n  if(req.cache==="only-if-cached"')
 # Never alter existing app files or add any global served runtime path.
 (p/'experiment').mkdir(exist_ok=False);(p/'experiment'/name).write_bytes(b)
 # Keep #480 immutable test module for still-open test.1 tabs/old workers. No new COS asset.
 prior=(previous/'engine.js').read_bytes()+b'\n;\n'+(work/'test-body.js').read_bytes()+b'\n;\n'+(previous/'ui.js').read_bytes()+b'\n'
 prior_sha=h(prior);require(prior_sha=='3fe6022fc6993b124c1e7f7eeb0f644b834056fb1cb883b49aa5b94e13d3410d','prior test module pin')
 prior_name='field-evidence-v1234-test1-'+prior_sha[:16]+'.js';(p/'experiment'/prior_name).write_bytes(prior)
 (p/'index.html').write_text(index);(p/'core.html').write_bytes(cb);(p/'coi-serviceworker.js').write_text(sw);vpath.write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n')
 subprocess.run(['node','--check',str(p/'coi-serviceworker.js')],check=True)
 (work/'syntax.mjs').write_bytes(b);subprocess.run(['node','--check',str(work/'syntax.mjs')],check=True)
 after=scan(root);changed={k for k in set(before)|set(after) if before.get(k)!=after.get(k)};wanted={'test-photoquality/'+x for x in ('index.html','core.html','coi-serviceworker.js','version-v118-test.json','experiment/'+name)}
 wanted.add('test-photoquality/experiment/'+prior_name);require(changed==wanted and len(after)==630,'overflow')
 return {'rootTreeBefore':tree(before),'rootTreeAfter':tree(after),'fileCount':len(after),'changed':{k:after[k] for k in sorted(changed)},'runtime':v['testRuntime'],'oldRuntimeUnchanged':OLD_JS,'rulesUnchanged':v['rulesSha256'],'allFiles':after}
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--root',type=pathlib.Path,required=True);a.add_argument('--baseline',type=pathlib.Path,required=True);a.add_argument('--source',type=pathlib.Path,required=True);a.add_argument('--work',type=pathlib.Path,required=True);a.add_argument('--previous',type=pathlib.Path,required=True);v=a.parse_args();v.work.mkdir(parents=True,exist_ok=True);out=apply(v.root,v.baseline,v.source,v.work,v.previous);(v.work/'receipt.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n');print(out['rootTreeAfter'],out['runtime'])
