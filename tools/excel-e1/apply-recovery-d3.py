"""Add D3 recovery exclusively to the D2 test lane (no change to formal runtime)."""
import hashlib,json,re,sys
from pathlib import Path
h=lambda b:hashlib.sha256(b).hexdigest()
root=Path(sys.argv[1]);t=root/'test-photoquality'
pins={'index.html':'0790858cd260629d615218db86770848eaea8d3a25a7adcb2eb7ad7b8fd0e6d6','core.html':'751053fcc6d247054b6044d9444acf7f70bb34e67651783f8700e081cc93cf55','version-v118-test.json':'cfed69cac879635f3ad7f71a246672e417a4c7fc60afeb637569b23a924b45b0','coi-serviceworker.js':'62f7a34c7e631e9038024778360bfcc057252cc43fd8f146f2aced4a3ff1eccf'}
scan=lambda:{p.relative_to(root).as_posix():h(p.read_bytes()) for p in root.rglob('*') if p.is_file()}
before=scan();assert all(before.get('test-photoquality/'+k)==v for k,v in pins.items()),'D3 must layer on exact D2 shell'
s={k:(t/k).read_text() for k in pins};m=json.loads(s['version-v118-test.json']);old=m.copy();m.update(version='1.23.5-test.4',publishedAt='2026-12-31',releaseRevision='v1235-excel-e1-recovery-d3',shellRevision='v1235-excel-e1-recovery-shell-d3',receiptRecovery='E1-D3')
js=Path(__file__).with_name('diag-d3.js').read_text();assert '</script' not in js.lower()
def one(a,o,n): assert a.count(o)==1,(o,a.count(o));return a.replace(o,n,1)
idx=s['index.html'];line=re.search(r'^const current=.*;$',idx,re.M).group(0);idx=one(idx,line,'const current='+json.dumps(m,ensure_ascii=False,separators=(',',':'))+';');idx=one(idx,old['shellRevision'],m['shellRevision']);idx=one(idx,'v1.23.5-test.3 Excel E1 回执诊断','v1.23.5-test.4 Excel E1 安全补传')
core=s['core.html'].replace(old['shellRevision'],m['shellRevision']);core=one(core,'<strong>版本：v1.23.5-test.3 Excel E1 回执诊断</strong>','<strong>版本：v1.23.5-test.4 Excel E1 安全补传</strong>');script=re.search(r'<script id="mp-receipt-diagnostic-d2">\n[\s\S]*?</script>',core).group(0);core=one(core,script,'<script id="mp-receipt-recovery-d3">\n'+js+'\n</script>');cb=core.encode()
sw=s['coi-serviceworker.js'];sw=one(sw,'APP_VERSION="'+old['version']+'"','APP_VERSION="'+m['version']+'"');sw=one(sw,'mingpai-shell-'+old['releaseRevision'],'mingpai-shell-'+m['releaseRevision']);sw=one(sw,'BOUND_CORE_REV="'+old['shellRevision']+'"','BOUND_CORE_REV="'+m['shellRevision']+'"');sw=one(sw,'BOUND_CORE_BYTES='+str(len(s['core.html'].encode())),'BOUND_CORE_BYTES='+str(len(cb)));sw=one(sw,pins['core.html'],h(cb))
for k,v in {'index.html':idx,'core.html':core,'coi-serviceworker.js':sw,'version-v118-test.json':json.dumps(m,ensure_ascii=False,indent=2)+'\n'}.items():(t/k).write_text(v)
after=scan();assert set(before)==set(after);assert {k for k in after if before[k]!=after[k]}=={'test-photoquality/'+k for k in pins};print(json.dumps({'changed':{k:after[k] for k in after if before[k]!=after[k]},'unchanged':len(after)-4},ensure_ascii=False))
