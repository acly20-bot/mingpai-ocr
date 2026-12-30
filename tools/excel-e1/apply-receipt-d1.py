"""Append exclusively read-only receipt diagnosis to accepted E1 test shell; preserve all other files."""
import hashlib,json,re,sys
from pathlib import Path
h=lambda b:hashlib.sha256(b).hexdigest()
root=Path(sys.argv[1]);t=root/'test-photoquality'
pins={'index.html':'8b0ab90d573bedb570616542bca9fac6a7881b3e183eba01bef81887a77f5883','core.html':'ea95a50be905c570636598897dc9b18325f0918edc3b22b4978cfcaf29ff31a9','version-v118-test.json':'ce455c98954c39022ddafce960b001a29fd5324b314731d62e99eaaf1b5665ea','coi-serviceworker.js':'60a9f431bf5aa76c2ea89c02eeb843132802dda22b5da37f9ced0309a6d9471c'}
scan=lambda:{p.relative_to(root).as_posix():h(p.read_bytes()) for p in root.rglob('*') if p.is_file()}
before=scan();assert all(before.get('test-photoquality/'+k)==v for k,v in pins.items()),'diagnostic must layer after exact E1'
s={k:(t/k).read_text() for k in pins};m=json.loads(s['version-v118-test.json']);old=m.copy();m.update(version='1.23.5-test.2',publishedAt='2026-12-31',releaseRevision='v1235-excel-e1-receipt-d1',shellRevision='v1235-excel-e1-receipt-shell-d1')
js=Path(__file__).with_name('diag.js').read_text();assert '</script' not in js.lower();m['receiptDiagnostic']='E1-D1'
def one(a,o,n): assert a.count(o)==1,(o,a.count(o));return a.replace(o,n,1)
idx=s['index.html'];line=re.search(r'^const current=.*;$',idx,re.M).group(0);idx=one(idx,line,'const current='+json.dumps(m,ensure_ascii=False,separators=(',',':'))+';');idx=one(idx,old['shellRevision'],m['shellRevision']);idx=one(idx,'v1.23.5-test.1 Excel E1 导出测试','v1.23.5-test.2 Excel E1 回执诊断')
core=s['core.html'].replace(old['shellRevision'],m['shellRevision']);core=one(core,'<strong>版本：v1.23.5-test.1 Excel E1 导出测试版</strong>','<strong>版本：v1.23.5-test.2 Excel E1 回执诊断</strong>');core=one(core,'</body>','<script id="mp-receipt-diagnostic-d1">\n'+js+'\n</script></body>');cb=core.encode()
sw=s['coi-serviceworker.js'];sw=one(sw,'APP_VERSION="'+old['version']+'"','APP_VERSION="'+m['version']+'"');sw=one(sw,'mingpai-shell-'+old['releaseRevision'],'mingpai-shell-'+m['releaseRevision']);sw=one(sw,'BOUND_CORE_REV="'+old['shellRevision']+'"','BOUND_CORE_REV="'+m['shellRevision']+'"');sw=one(sw,'BOUND_CORE_BYTES='+str(len(s['core.html'].encode())),'BOUND_CORE_BYTES='+str(len(cb)));sw=one(sw,pins['core.html'],h(cb));
for k,v in {'index.html':idx,'core.html':core,'coi-serviceworker.js':sw,'version-v118-test.json':json.dumps(m,ensure_ascii=False,indent=2)+'\n'}.items():(t/k).write_text(v)
after=scan();assert set(before)==set(after);assert {k for k in after if before[k]!=after[k]}=={'test-photoquality/'+k for k in pins};print(json.dumps({'changed':{k:after[k] for k in after if before[k]!=after[k]},'unchanged':len(after)-4},ensure_ascii=False))
