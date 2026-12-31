"""E3 isolated shell overlay on exact E2h release."""
import hashlib,json,re,sys,base64
from pathlib import Path
h=lambda b:hashlib.sha256(b).hexdigest()
root=Path(sys.argv[1]);t=root/'test-photoquality'
pins={'index.html':'49d3e64f0e2013787e6445d1c91683b408d7133c55771ec6de0bebd197fc7d04','core.html':'904cc893d31565ddb21256e07c258f3a87b87dad2d4d948a609306a6205f1f0f','coi-serviceworker.js':'aa8d15eb8359094d2dcee9c895c8c6105a20b447a9ed37f3f351cd0d24251c5a','version-v118-test.json':'b3f092694e54ab10b80d469f90b083fc347fdbb11626e320b5a3dcbd9fe6d06e'}
scan=lambda:{p.relative_to(root).as_posix():h(p.read_bytes()) for p in root.rglob('*') if p.is_file()}
before=scan();assert all(before.get('test-photoquality/'+k)==v for k,v in pins.items())
s={k:(t/k).read_text() for k in pins};m=json.loads(s['version-v118-test.json']);old=m.copy()
component='7c026bc06a15c54040711e50d04ebd8c8816cff0df0ae442b0f9c93b7deb8ec0'
m.update(version='1.23.5-test.6',releaseRevision='v1235-excel-e3',shellRevision='v1235-excel-e3-shell',publishedAt='2026-12-31')
m['excelExport']={'file':'lims-export-v1190-excel-e3-date-hidden.js','sha256':component,'bytes':113931,'version':'1.19.0-excel.e3h'}
def one(a,o,n):assert a.count(o)==1,(o,a.count(o));return a.replace(o,n,1)
idx=s['index.html'];line=re.search(r'^const current=.*;$',idx,re.M).group(0);idx=one(idx,line,'const current='+json.dumps(m,ensure_ascii=False,separators=(',',':'))+';')
idx=one(idx,old['shellRevision'],m['shellRevision']);idx=one(idx,'v1.23.5-test.5 Excel E2 导出测试','v1.23.5-test.6 Excel E3 完成日期测试')
idx=one(idx,old['excelExport']['file'],m['excelExport']['file']);idx=idx.replace("1.19.0-excel.e2h","1.19.0-excel.e3h");idx=one(idx,'sha256-'+base64.b64encode(bytes.fromhex(old['excelExport']['sha256'])).decode(),'sha256-'+base64.b64encode(bytes.fromhex(component)).decode())
core=s['core.html'].replace(old['shellRevision'],m['shellRevision']);core=one(core,'<strong>版本：v1.23.5-test.5 Excel E2 导出测试</strong>','<strong>版本：v1.23.5-test.6 Excel E3 完成日期测试</strong>');cb=core.encode()
sw=s['coi-serviceworker.js'];sw=one(sw,'APP_VERSION="'+old['version']+'"','APP_VERSION="'+m['version']+'"');sw=one(sw,'mingpai-shell-'+old['releaseRevision'],'mingpai-shell-'+m['releaseRevision']);sw=one(sw,'BOUND_CORE_REV="'+old['shellRevision']+'"','BOUND_CORE_REV="'+m['shellRevision']+'"');sw=one(sw,'BOUND_CORE_BYTES='+str(len(s['core.html'].encode())),'BOUND_CORE_BYTES='+str(len(cb)));sw=one(sw,pins['core.html'],h(cb))
for k,v in {'index.html':idx,'core.html':core,'coi-serviceworker.js':sw,'version-v118-test.json':json.dumps(m,ensure_ascii=False,indent=2)+'\n'}.items():(t/k).write_text(v)
after=scan();assert set(before)==set(after);assert {k for k in after if before[k]!=after[k]}=={'test-photoquality/'+k for k in pins}
print(json.dumps({'changed':{k:after[k] for k in after if before[k]!=after[k]},'unchanged':len(after)-4},ensure_ascii=False))
