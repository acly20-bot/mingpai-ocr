#!/usr/bin/env python3
"""Rebuild test-only shell from exact #483; preserve every application byte."""
from pathlib import Path
import argparse,json,hashlib,gzip,base64,re,subprocess
OLD_TREE='bd07e0015c15e5b9b23504ae487fbd4070fa6c5f22c61e7d5113d7fe328e4bb1'
SHA='9193fe87233259e3425cdf0bf60c6645782ac12d1fca31abfe76826425ddbdb3'
SIZE=11045595
GZIP_NAME='index-v1234-field-test4-r1-9193fe872332.js'
RAW_NAME=GZIP_NAME[:-3]+'-raw.js'
COS='https://mingpai-ocr-1387910526.cos.ap-guangzhou.myqcloud.com/assets/'
OLD_REV='v1234-field-evidence-test4-r1-9193fe872332'
OLD_SHELL='v1234-field-evidence-test4-shell-r1-9193fe872332'
REV='v1234-field-evidence-test4-1-r1-9193fe872332'
SHELL='v1234-field-evidence-test4-1-shell-r1-9193fe872332'
V='1.23.4-test.4.1'
h=lambda b:hashlib.sha256(b).hexdigest()
def scan(p):return {x.relative_to(p).as_posix():h(x.read_bytes()) for x in p.rglob('*') if x.is_file()}
def tree(d):return h(json.dumps(d,sort_keys=True,ensure_ascii=False,separators=(',',':')).encode())
def edit(s,o,n,times=1):
 assert s.count(o)==times, (o[:100],s.count(o),times)
 return s.replace(o,n)
def go(root,out):
 pre=scan(root);assert tree(pre)==OLD_TREE and len(pre)==632
 test=root/'test-photoquality';manifest=test/'version-v118-test.json';m=json.loads(manifest.read_bytes());pin=m['testRuntime'];main=(test/'experiment'/pin['file']).read_bytes()
 assert len(main)==SIZE and h(main)==SHA and pin['sha256']==SHA and m['version']=='1.23.4-test.4'
 out.mkdir(parents=True,exist_ok=True);cos=out/'COS';cos.mkdir(exist_ok=True)
 # Stable gzip artifact. Pin the wire bytes as well as the existing decompressed runtime.
 zipped=gzip.compress(main,compresslevel=6,mtime=0)
 # Python 3.13+ sets the gzip OS header to 255; normalize to the verified Linux transport byte.
 assert zipped[:9]==bytes.fromhex("1f8b08000000000000") and zipped[9] in (3,255)
 zipped=zipped[:9]+bytes([3])+zipped[10:]
 assert h(zipped)=="a051b550df863d1363c5e60cbb45e278770c6f4f1e3497803a0801e8d4b35c8c"
 (cos/GZIP_NAME).write_bytes(zipped);(cos/RAW_NAME).write_bytes(main)
 assert gzip.decompress(zipped)==main
 v={**m,'version':V,'releaseRevision':REV,'shellRevision':SHELL,'mainJs':GZIP_NAME,'runtimeFiles':[GZIP_NAME],'runtimeSha256':SHA,'transportEncoding':'gzip','transportSha256':h(zipped),'transportBytes':len(zipped),'fallbackMainJs':RAW_NAME}
 del v['testRuntime'] # older update verifier will use the COS mainJs, not the old GH experiment file
 for f in ['core.html','index.html','coi-serviceworker.js']:
  path=test/f;s=path.read_text();s=s.replace(OLD_REV,REV).replace(OLD_SHELL,SHELL).replace(m['version'],V)
  if f=='core.html':
   s=edit(s,"  const MAIN='./experiment/"+pin['file']+"';\n  const MAIN_DIRECT=MAIN;",f"  const MAIN='./runtime/{GZIP_NAME}?v={SHELL}';\n  const MAIN_DIRECT='{COS+GZIP_NAME}';")
   s=edit(s,'  const MAIN_ORIGINAL=MAIN;\n  const MAIN_ORIGINAL_DIRECT=MAIN;',f"  const MAIN_ORIGINAL='./runtime/{RAW_NAME}?v={SHELL}';\n  const MAIN_ORIGINAL_DIRECT='{COS+RAW_NAME}?v={SHELL}';")
   formal=(root/'core.html').read_text();start=formal.index('      const sources=currentWorker?');end=formal.index('      const attach=',start)
   s=edit(s,"      const sources=[MAIN,MAIN+'?retry=1'];\n",formal[start:end])
   s=s.replace('// generated, independently pinned test-only module','// exact test.4 application bytes: COS gzip and raw decode to the same SHA-256')
  elif f=='index.html':
   inline=re.search(r'^const current=(.*);$',s,re.M);assert inline
   s=edit(s,inline.group(0),'const current='+json.dumps(v,separators=(',',':'),ensure_ascii=False)+';')
   # Existing formal fallback logic is in core. Make future user-requested test updates resilient to compressed failure too.
   s=edit(s,"if(m.mainJs===current.mainJs&&m.runtimeSha256===current.runtimeSha256)return;const r=await get(new URL(m.mainJs,runtimeRoot).href,90000),bytes=await r.arrayBuffer();if(await digest(bytes)!==m.runtimeSha256)throw Error('主程序校验不一致');",
"""if(m.mainJs===current.mainJs&&m.runtimeSha256===current.runtimeSha256)return;
let failure=null,r=null,bytes=null;
const primary=m.mainJs,raw=safeName(m.fallbackMainJs)&&m.fallbackMainJs===primary.replace(/\\.js$/,'-raw.js')?m.fallbackMainJs:null;
for(const file of [...new Set([primary,raw].filter(Boolean))]){try{const res=await get(new URL(file,runtimeRoot).href,90000),buf=await res.arrayBuffer();if(await digest(buf)!==m.runtimeSha256)throw Error('主程序校验不一致');r=res;bytes=buf;break}catch(e){failure=e;}}
if(!r||!bytes)throw failure||Error('主程序校验不一致');""")
  else:
   sri='sha256-'+base64.b64encode(bytes.fromhex(SHA)).decode()
   s=edit(s,'const GZIP_RUNTIME_FILE="'+m['mainJs']+'";','const GZIP_RUNTIME_FILE="'+GZIP_NAME+'";\nconst RAW_RUNTIME_FILE="'+RAW_NAME+'";')
   s=edit(s,'const GZIP_INTEGRITY="sha256-'+base64.b64encode(bytes.fromhex(m['runtimeSha256'])).decode()+'";',f'const GZIP_INTEGRITY="{sri}";')
   s=edit(s,'const GZIP_DECODED_HEX="'+m['runtimeSha256']+'";',f'const GZIP_DECODED_HEX="{SHA}";')
   s=edit(s,'const GZIP_DECODED_BYTES=10978418;',f'const GZIP_DECODED_BYTES={SIZE};')
   assert not any(x in s for x in ['const TEST_MODULE_SHA="'+m['runtimeSha256']+'"'])
   # Keep established formal proxy; require decoded integrity for raw transport and both cache paths.
   s=edit(s,'  const compressed=rel===GZIP_RUNTIME_FILE;','  const compressed=rel===GZIP_RUNTIME_FILE, pinnedMain=compressed||rel===RAW_RUNTIME_FILE;')
   s=edit(s,'  if(hit)return isolate(hit);','  if(hit){if(!pinnedMain)return isolate(hit);const bytes=await hit.arrayBuffer();if(bytes.byteLength===GZIP_DECODED_BYTES&&[...new Uint8Array(await crypto.subtle.digest("SHA-256",bytes))].map(x=>x.toString(16).padStart(2,"0")).join("")===GZIP_DECODED_HEX){const h=new Headers(hit.headers);ctype(rel,h);h.delete("Content-Encoding");h.delete("Content-Length");h.delete("Content-Disposition");return isolate(new Response(bytes,{status:hit.status,headers:h}))}}')
   # A previous GH test4 warm cache may be reused locally but only after exact bytes match. No GH fetch.
   s=edit(s,'  const options={mode:"cors",credentials:"omit",cache:"no-store"};',
f'''  if(pinnedMain){{
    try{{
      const old=await (await caches.open("mingpai-shell-{OLD_REV}")).match(new URL("./experiment/{pin['file']}",scopeUrl));
      if(old?.ok){{const b=await old.arrayBuffer();if(b.byteLength===GZIP_DECODED_BYTES&&[...new Uint8Array(await crypto.subtle.digest("SHA-256",b))].map(x=>x.toString(16).padStart(2,"0")).join("")===GZIP_DECODED_HEX){{const clean=isolate(new Response(b,{{headers:{{"Content-Type":"application/javascript; charset=utf-8","Cross-Origin-Resource-Policy":"same-origin"}}}}));const saving=cache.put(key,clean.clone()).catch(()=>{{}});if(event?.waitUntil)event.waitUntil(saving);else await saving;return clean;}}}}
    }}catch{{}}
  }}
  const options={{mode:"cors",credentials:"omit",cache:"no-store"}};''')
   s=edit(s,'  if(compressed){options.integrity=GZIP_INTEGRITY;options.cache="force-cache";}', '  if(pinnedMain){options.integrity=GZIP_INTEGRITY;options.cache="force-cache";}')
   s=edit(s,'{up:await fetch(target,options),cleanWire:compressed}','{up:await fetch(target,options),cleanWire:pinnedMain}')
   # Fetch's SRI protects bytes, but a stale/wrong MIME is also a bad COS configuration; retry the raw route.
   s=edit(s,'  if(!up.ok)throw new Error("COS "+up.status);','  if(!up.ok)throw new Error("COS "+up.status);\n  if(pinnedMain&&!/^(?:application|text)\\/javascript(?:;|$)/i.test(up.headers.get("Content-Type")||""))throw new Error("COS main MIME");')
   # Remove old GH runtime prefetch and interceptor. Existing experiment files stay available for rollback.
   a=s.index('const TEST_MODULE_URL=');b=s.index('self.addEventListener("install"',a);s=s[:a]+s[b:]
   s=edit(s,'  await loadTestModule(new Request(TEST_MODULE_URL));\n','')
   s=edit(s,'  if(req.method==="GET"&&url.origin===scopeUrl.origin&&url.pathname===new URL(TEST_MODULE_URL).pathname){e.respondWith(loadTestModule(req));return;}\n','')
   core=(test/'core.html').read_bytes()
   s=edit(s,'const BOUND_CORE_BYTES='+str(len((out/'old-core').read_bytes()))+';',f'const BOUND_CORE_BYTES={len(core)};')
   s=edit(s,'const BOUND_CORE_SHA="'+h((out/'old-core').read_bytes())+'";',f'const BOUND_CORE_SHA="{h(core)}";')
   assert 'loadTestModule' not in s
  path.write_text(s)
 manifest.write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n')
 assert json.loads(re.search(r'^const current=(.*);$',(test/'index.html').read_text(),re.M).group(1))==v
 for path in [test/'coi-serviceworker.js']:
  subprocess.run(['node','--check',str(path)],check=True)
 post=scan(root);delta={k:post[k] for k in pre if pre[k]!=post[k]};expected={'test-photoquality/'+k for k in ['index.html','core.html','coi-serviceworker.js','version-v118-test.json']}
 assert set(post)==set(pre) and set(delta)==expected
 receipt={'inputTree':tree(pre),'outputTree':tree(post),'changed':delta,'allFileCount':len(post),'unchanged':len(post)-len(delta),'runtimeShaUnchanged':SHA,'decodedBytes':SIZE,'cos':[{'name':GZIP_NAME,'contentType':'application/javascript','encoding':'gzip','wireSHA':h(zipped),'wireBytes':len(zipped)},{'name':RAW_NAME,'contentType':'application/javascript','encoding':None,'wireSHA':SHA,'wireBytes':SIZE}], 'headerShared':{'Cache-Control':'public, max-age=31536000, immutable','Access-Control-Allow-Origin':'* or https://acly20-bot.github.io'},'rulesShaUnchanged':v['rulesSha256'],'deployed':False}
 (out/'receipt.json').write_text(json.dumps(receipt,indent=2,ensure_ascii=False)+'\n');return receipt
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--root',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();a.out.mkdir(exist_ok=True,parents=True);(a.out/'old-core').write_bytes((a.root/'test-photoquality/core.html').read_bytes());print(json.dumps(go(a.root,a.out),ensure_ascii=False))
