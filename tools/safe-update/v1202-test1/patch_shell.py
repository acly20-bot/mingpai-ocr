from pathlib import Path
import hashlib,json,re,subprocess,sys,tempfile
# Apply to the already generated test.1.6 candidate, never to root production.
root=Path(sys.argv[1]);p=root/'test-photoquality';assert p.is_dir()
before={str(f.relative_to(root)):hashlib.sha256(f.read_bytes()).hexdigest() for f in root.rglob('*') if f.is_file()}
def once(s,a,b):
 assert s.count(a)==1,(a[:100],s.count(a))
 return s.replace(a,b,1)
def script(s,id,body):
 a=re.compile(r'<script id="'+re.escape(id)+r'">[\s\S]*?</script>');assert len(a.findall(s))==1;return a.sub(lambda _:body,s,count=1)
m=json.loads((p/'version-v118-test.json').read_text());assert m['version']=='1.20.1-test.1.6'
rules=(p/m['rules']).read_bytes();pack=json.loads(rules);rulehash=hashlib.sha256(rules).hexdigest();assert rulehash=='6337a07cbf903a78a5858c092be6a25077a4d8bd728d5d0282ecc1803d693f18'
newrule='recognition-rules-v1184-r15.json';(p/newrule).write_bytes(rules)
m.update(version='1.20.2-test.1',releaseRevision='v1202-update-r1',shellRevision='v1202-shell-r1',mainJs='index-v1202-update-test1.js',runtimeFiles=['index-v1202-update-test1.js'],runtimeSha256='8541eb93727f984c532d4f0ee566903732798bb20492071a188fb51288b8574e',rules=newrule,rulesVersion=pack['rulesVersion'],rulesSha256=rulehash,publishedAt='2026-12-05')
js=(Path(__file__).parent/'update.js').read_text().replace('__CURRENT__',json.dumps(m,ensure_ascii=False,separators=(',',':')))
s=(p/'index.html').read_text();s=script(s,'mingpai-open-version-check','<script id="mp-safe-update-v1202">\n'+js+'\n</script>');s=script(s,'v118-upgrade-probe','');s=once(s,'v1.20.1-test.1.6 裁剪按钮简化测试版','v1.20.2-test.1 安全更新测试版');s=once(s,'rev=v1201-thumbnail-test16','rev='+m['shellRevision']);(p/'index.html').write_text(s)
s=(p/'core.html').read_text();s=once(s,'v1.20.1-test.1.6 裁剪按钮简化测试版','v1.20.2-test.1 安全更新测试版');assert s.count('index-v1201-thumbnail-test1.5.js')==2 and s.count('1.20.1-test.1.6-crop-r1')==4;s=s.replace('index-v1201-thumbnail-test1.5.js',m['mainJs']).replace('1.20.1-test.1.6-crop-r1',m['shellRevision']);s=once(s,'./recognition-rules-v1184.json?r=20261127-r11','./'+newrule);s=once(s,'mingpai-recognition-rules-v1184-test-cache-r11','mingpai-update-rules-'+rulehash)
# Seed the new isolated rule cache only from the accepted prior version (offline migration).
s=once(s,"  const realGet=Storage.prototype.getItem,realSet=Storage.prototype.setItem;", "  const realGet=Storage.prototype.getItem,realSet=Storage.prototype.setItem;\n  try{if(!realGet.call(localStorage,newKey)){const raw=realGet.call(localStorage,'mingpai-recognition-rules-v1184-test-cache-r11'),p=JSON.parse(raw||'null');if(p?.rulesVersion==="+json.dumps(pack['rulesVersion'])+"&&p.schemaVersion===1&&Array.isArray(p.rules))realSet.call(localStorage,newKey,raw)}}catch{}")
a=s.index('<script>\n(function(){\n  var b=document.getElementById(\'reloadLatestBtn\');');b=s.index('</script>',a)+len('</script>');s=s[:a]+'''<script>
(function(){const b=document.getElementById('reloadLatestBtn');if(!b)return;b.textContent='检查更新';b.addEventListener('click',()=>{try{if(parent!==window&&typeof parent.mingpaiCheckUpdateV1202==='function')parent.mingpaiCheckUpdateV1202();else alert('请通过设备铭牌识别入口检查更新。')}catch{}});})();
</script>'''+s[b:];(p/'core.html').write_text(s)
s=(p/'coi-serviceworker.js').read_text();s=once(s,'const APP_VERSION="1.20.1-test.1.6";','const APP_VERSION="1.20.2-test.1";');s=once(s,'mingpai-shell-v1201-test16-crop-r1','mingpai-shell-v1202-test1-r1');s=once(s,'"./version-v118-test.json"];','"./version-v118-test.json","./'+newrule+'"];');s=once(s,'  for(const k of await caches.keys())if(k.startsWith("mingpai-shell-v118-test-")&&k!==SHELL_CACHE)await caches.delete(k);','  // Preserve old caches during the safety trial.');s=once(s,'    if(url.pathname.endsWith("/version-v118-test.json")){','    if(url.pathname.endsWith("/version-v118-test.json")&&url.searchParams.has("mpcheck")){\n      e.respondWith(fetch(req,{cache:"no-store"}).then(isolate).catch(()=>new Response("{}",{status:503,headers:{"Content-Type":"application/json"}})));return;\n    }\n    if(url.pathname.endsWith("/version-v118-test.json")){');(p/'coi-serviceworker.js').write_text(s)
(p/'version-v118-test.json').write_text(json.dumps(m,ensure_ascii=False,indent=2)+'\n')
after={str(f.relative_to(root)):hashlib.sha256(f.read_bytes()).hexdigest() for f in root.rglob('*') if f.is_file()};assert all(after[k]==v for k,v in before.items() if not k.startswith('test-photoquality/'));assert set(after)-set(before)=={'test-photoquality/'+newrule};assert {k for k in before if before[k]!=after[k]}=={'test-photoquality/'+n for n in ['index.html','core.html','coi-serviceworker.js','version-v118-test.json']}
for n in ['index.html','core.html','coi-serviceworker.js']:
 s=(p/n).read_text();scripts=[s] if n.endswith('.js') else re.findall(r'<script[^>]*>(.*?)</script>',s,re.I|re.S)
 for js in scripts:
  if js.strip():
   with tempfile.NamedTemporaryFile(suffix='.mjs',mode='w',encoding='utf-8') as f:
    f.write(js);f.flush();subprocess.run(['node','--check',f.name],check=True)
print('PASS stable 6 files unchanged, only test shell and pinned rule changed, syntax passed')
print(json.dumps(m,ensure_ascii=False))
