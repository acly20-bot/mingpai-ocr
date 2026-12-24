from pathlib import Path
import sys,json,hashlib,re,subprocess
root=Path(sys.argv[1]); partial='--preview' in sys.argv
H=lambda b:hashlib.sha256(b).hexdigest()
def scan():return {p.relative_to(root).as_posix():H(p.read_bytes()) for p in root.rglob('*') if p.is_file()}
def tree(d):return H(json.dumps(d,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode())
pre=scan()
if not partial:assert len(pre)==632 and tree(pre)=='b18e37f1ba9371d64ba0f4fa3dcf1ca2cf0a249354a5c42edeaf363433fee342'
oldpins={'index.html':'c4e795cbd64f7c7dea32f1747fe5411f7f4ab0a5400adfe8836ab7e3bb59ea3a','core.html':'ca52c79ca32e6a7ebc8be2b6ca56be40b0f57b3bd7cbdd61c527c1165452cb3f','coi-serviceworker.js':'223ffe7e0e7bd579396add5782a0f3556334c986d83a2d0abb6cc9e622750ce2','version-v118-test.json':'6c360ff6da80f8e318eef963b11f0b12f33c4d923a89d9256b4ce960922aefea'}
pins={'index.html':'bf783022fd2c84f38736cd20d21e3516d6cfd0ed74f2494c3effdafb0ebd81a8','core.html':'669003787ca11fddf9f92435ef9f190f278cae65629411fba5537c5d4d311500','coi-serviceworker.js':'16d4b6030c4f97abec7203f2b1c942dfbad070de90e7c2de62c6af41332edabb','version-v118-test.json':'13adee1c2e15f6ee8c085721b5b8a6955de30da024fa4ce0ab67479295ffe638'}
for k,v in pins.items():assert pre['test-photoquality/'+k]==v and pre[k]==oldpins[k]
test=root/'test-photoquality';rev='v1234-main-formal-r1-rules-r17';shell='v1234-main-formal-shell-r1-rules-r17';oldrev='v1234-field-evidence-test4-1-r1-9193fe872332';oldshell='v1234-field-evidence-test4-1-shell-r1-9193fe872332'
def one(s,a,b):
 assert s.count(a)==1,(a,s.count(a));return s.replace(a,b)
m=json.loads((test/'version-v118-test.json').read_text());m.update(version='1.23.4',publishedAt='2026-12-25',releaseRevision=rev,shellRevision=shell)
assert m['runtimeSha256']=='9193fe87233259e3425cdf0bf60c6645782ac12d1fca31abfe76826425ddbdb3'
assert m['transportSha256']=='a051b550df863d1363c5e60cbb45e278770c6f4f1e3497803a0801e8d4b35c8c'
s=(test/'index.html').read_text();s=one(s,re.search(r'^const current=.*;$',s,re.M).group(0),'const current='+json.dumps(m,ensure_ascii=False,separators=(',',':'))+';')
s=one(s,'<title>设备铭牌识别｜v1.23.4-test.4.1 字段证据辅助测试</title>','<title>设备铭牌识别｜v1.23.4 正式版</title>');s=s.replace(oldshell,shell)
(root/'index.html').write_text(s)
s=(test/'core.html').read_text().replace(oldshell,shell);s=one(s,"const FLAG='mingpai-photoquality-coi-reload';","const FLAG='mingpai-formal-coi-reload';")
s=one(s,'版本：v1.23.4-test.4.1 上下页码跳转测试','版本：v1.23.4 正式版')
# Presentation-only: preserve the tested runtime and processing, including automatic rotation and its toggle.
s=one(s,'</head>','<style id="mp-formal-hide-test-diagnostics">\n.mp-field-entry,button[data-mp-field-open],[data-mp-field-panel],#mpR19CropDirection,#v1223OriStatus{display:none!important}\n</style>\n</head>')
(root/'core.html').write_text(s)
s=(test/'coi-serviceworker.js').read_text().replace(oldrev,rev).replace(oldshell,shell)
s=one(s,'const APP_VERSION="1.23.4-test.4.1";','const APP_VERSION="1.23.4";')
s=one(s,'const scopeUrl=new URL(self.registration.scope);','const scopeUrl=new URL(self.registration.scope);\nconst siblingScopes=["test-photoquality","quiz"].map(part=>new URL("./"+part+"/",scopeUrl).pathname);')
s=one(s,'  const req=e.request,url=new URL(req.url);','  const req=e.request,url=new URL(req.url);\n  if(url.origin===scopeUrl.origin&&siblingScopes.some(prefix=>url.pathname===prefix.slice(0,-1)||url.pathname.startsWith(prefix)))return;')
s=one(s,'const BOUND_CORE_BYTES=66026;',f'const BOUND_CORE_BYTES={len((root/"core.html").read_bytes())};')
s=one(s,'const BOUND_CORE_SHA="669003787ca11fddf9f92435ef9f190f278cae65629411fba5537c5d4d311500";',f'const BOUND_CORE_SHA="{H((root/"core.html").read_bytes())}";')
(root/'coi-serviceworker.js').write_text(s);subprocess.run(['node','--check',str(root/'coi-serviceworker.js')],check=True)
(root/'version-v118-test.json').write_text(json.dumps(m,ensure_ascii=False,indent=2)+'\n')
post=scan();delta={k:post[k] for k in pre if pre[k]!=post[k]};assert set(pre)==set(post) and set(delta)==set(pins)
print(json.dumps(dict(inputTree=tree(pre),outputTree=tree(post),changed=delta,unchanged=len(post)-4,files=len(post)),ensure_ascii=False))
