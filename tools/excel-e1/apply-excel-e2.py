"""E2 isolated shell overlay on exact D3 release."""
import hashlib,json,re,sys,base64
from pathlib import Path
h=lambda b:hashlib.sha256(b).hexdigest()
root=Path(sys.argv[1]);t=root/'test-photoquality'
pins={'index.html':'9db09de4cfa71736a40a9b79a9d5faac75380b4183e554f3a083a4ffe14d02d6','core.html':'2b57f1b511b60c149f92d7ffebd50f5d2cddf6e572cfbcd3a9a265a397345975','coi-serviceworker.js':'271f52bdd9dca9317fcec37d66f63039644876b7847f1e308243839b99d28d6c','version-v118-test.json':'6461910bc20618daab015e8432582e757713c17bee634ac053dbe9969ce03f2f'}
scan=lambda:{p.relative_to(root).as_posix():h(p.read_bytes()) for p in root.rglob('*') if p.is_file()}
before=scan();assert all(before.get('test-photoquality/'+k)==v for k,v in pins.items())
s={k:(t/k).read_text() for k in pins};m=json.loads(s['version-v118-test.json']);old=m.copy()
component='8f07154aceb343932cf7112d0b5b0e95926ef411efd8fee468f5c85959831072'
m.update(version='1.23.5-test.5',releaseRevision='v1235-excel-e2',shellRevision='v1235-excel-e2-shell',publishedAt='2026-12-31')
m['excelExport']={'file':'lims-export-v1190-excel-e2-hidden.js','sha256':component,'bytes':111009,'version':'1.19.0-excel.e2h'}
def one(a,o,n):assert a.count(o)==1,(o,a.count(o));return a.replace(o,n,1)
idx=s['index.html'];line=re.search(r'^const current=.*;$',idx,re.M).group(0);idx=one(idx,line,'const current='+json.dumps(m,ensure_ascii=False,separators=(',',':'))+';')
idx=one(idx,old['shellRevision'],m['shellRevision']);idx=one(idx,'v1.23.5-test.4 Excel E1 安全补传','v1.23.5-test.5 Excel E2 导出测试')
idx=one(idx,'lims-export-v1190-excel-e1.js','lims-export-v1190-excel-e2-hidden.js');idx=idx.replace("1.19.0-excel.e1","1.19.0-excel.e2h");idx=one(idx,'sha256-s6aryOoNhl6d+iPs3aN67vV1QfPQz+oGkeBM6z4nrdg=','sha256-'+base64.b64encode(bytes.fromhex(component)).decode())
idx=one(idx,"a.download=(op||'未填写检定员')+'_'+stamp.slice(0,-2)+'.xlsx';","a.download=mod.filename(rows);")
core=s['core.html'].replace(old['shellRevision'],m['shellRevision']);core=one(core,'<strong>版本：v1.23.5-test.4 Excel E1 安全补传</strong>','<strong>版本：v1.23.5-test.5 Excel E2 导出测试</strong>');cb=core.encode()
sw=s['coi-serviceworker.js'];sw=one(sw,'APP_VERSION="'+old['version']+'"','APP_VERSION="'+m['version']+'"');sw=one(sw,'mingpai-shell-'+old['releaseRevision'],'mingpai-shell-'+m['releaseRevision']);sw=one(sw,'BOUND_CORE_REV="'+old['shellRevision']+'"','BOUND_CORE_REV="'+m['shellRevision']+'"');sw=one(sw,'BOUND_CORE_BYTES='+str(len(s['core.html'].encode())),'BOUND_CORE_BYTES='+str(len(cb)));sw=one(sw,pins['core.html'],h(cb))
for k,v in {'index.html':idx,'core.html':core,'coi-serviceworker.js':sw,'version-v118-test.json':json.dumps(m,ensure_ascii=False,indent=2)+'\n'}.items():(t/k).write_text(v)
after=scan();assert set(before)==set(after);assert {k for k in after if before[k]!=after[k]}=={'test-photoquality/'+k for k in pins}
print(json.dumps({'changed':{k:after[k] for k in after if before[k]!=after[k]},'unchanged':len(after)-4},ensure_ascii=False))
