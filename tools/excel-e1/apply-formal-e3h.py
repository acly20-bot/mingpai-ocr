"""Promote the accepted E3h export only, preserving frozen v1.23.5 OCR and test lane."""
import hashlib,json,re,sys
from pathlib import Path
root=Path(sys.argv[1]);t=root/'test-photoquality'
h=lambda b:hashlib.sha256(b).hexdigest()
scan=lambda:{p.relative_to(root).as_posix():h(p.read_bytes()) for p in root.rglob('*') if p.is_file()}
before=scan(); assert len(before)==632
pins={'index.html':'eafe3318dba5f2be13a11a1941056707befb5b498ac199d74811d872e66850e3','core.html':'d746b76f37e346611d9aaee5529685d96ee11d53ca2f703721506b461eb2e061','coi-serviceworker.js':'f1b59a5831340383ada05462e7cc0853f7f6b0ee211fc589e8e88bc49ab7907f','version-v118-test.json':'066bfbe87749f810310ba16a6dc1da6832008ae96a0340db7421075be92d04ec'}
testpins={'index.html':'f84aef700773903a4792f04cf36d0621545272167c1ad1ce897036db50dfc574','core.html':'ca269a7adc33f182e630579588a6f10d12b3563a296e205b837d7a1d77049944','coi-serviceworker.js':'c54c140f389ee12f946c3064a52d933b7cf8ac315e808d9621204161f3737f92','version-v118-test.json':'c775977d66294944c02954e0668dc980c8344ed57662e1de29e6bee85f7df31f'}
assert all(before.get(k)==v for k,v in pins.items());assert all(before.get('test-photoquality/'+k)==v for k,v in testpins.items())
s={k:(root/k).read_text() for k in pins};m=json.loads(s['version-v118-test.json']);old=m.copy();tm=json.loads((t/'version-v118-test.json').read_text())
for k in ['mainJs','runtimeSha256','rules','rulesSha256','rulesVersion','transportSha256','fallbackMainJs']:assert m[k]==tm[k]
m.update(version='1.23.6',releaseRevision='v1236-excel-e3h-formal-r1-rules-r17',shellRevision='v1236-excel-e3h-formal-shell-r1-rules-r17',publishedAt='2026-12-31',excelExport=tm['excelExport'])
def one(a,o,n):assert a.count(o)==1,(o[:100],a.count(o));return a.replace(o,n,1)
idx=s['index.html'];line=re.search(r'^const current=.*;$',idx,re.M).group(0);idx=one(idx,line,'const current='+json.dumps(m,ensure_ascii=False,separators=(',',':'))+';')
idx=one(idx,old['shellRevision'],m['shellRevision']);idx=one(idx,'v1.23.5 正式版','v1.23.6 正式版')
# The exact accepted export implementation, without diagnostic/recovery UI or any other test shell code.
def export_section(x):return x[x.index('  let limsExportLoading=null,limsExportBusy=false;'):x.index('    finally{limsExportBusy=false}',x.index('  let limsExportLoading=null,limsExportBusy=false;'))+len('    finally{limsExportBusy=false}')]
idx=one(idx,export_section(idx),export_section((t/'index.html').read_text()))
core=s['core.html'].replace(old['shellRevision'],m['shellRevision']);core=one(core,'v1.23.5 正式版','v1.23.6 正式版');cb=core.encode()
sw=s['coi-serviceworker.js'];sw=one(sw,'APP_VERSION="'+old['version']+'"','APP_VERSION="'+m['version']+'"');sw=one(sw,'mingpai-shell-'+old['releaseRevision'],'mingpai-shell-'+m['releaseRevision']);sw=one(sw,'BOUND_CORE_REV="'+old['shellRevision']+'"','BOUND_CORE_REV="'+m['shellRevision']+'"');sw=one(sw,'BOUND_CORE_BYTES='+str(len(s['core.html'].encode())),'BOUND_CORE_BYTES='+str(len(cb)));sw=one(sw,pins['core.html'],h(cb))
for k,v in {'index.html':idx,'core.html':core,'coi-serviceworker.js':sw,'version-v118-test.json':json.dumps(m,ensure_ascii=False,indent=2)+'\n'}.items():(root/k).write_text(v)
after=scan();assert set(before)==set(after);assert {k for k in after if before[k]!=after[k]}==set(pins)
print(json.dumps({'formal':{k:after[k] for k in pins},'unchanged':len(after)-4},ensure_ascii=False))
