"""Temporary E1 test-only shell overlay after frozen #490 byte gate. Fail on any other input."""
import hashlib,json,re,sys,base64
from pathlib import Path
H=lambda b:hashlib.sha256(b).hexdigest()
scan=lambda root:{p.relative_to(root).as_posix():H(p.read_bytes()) for p in root.rglob('*') if p.is_file()}
tree=lambda v:H(json.dumps(v,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode())
root=Path(sys.argv[1]).resolve()
expected='40e2d887545a257649eedfc6a62dced41faa85da670fa79f33fc1346125dca68'
before=scan(root)
preview='--preview4' in sys.argv
assert (len(before)==632 and tree(before)==expected) or (preview and len(before)==4),'E1 requires frozen 632-file #490 baseline; do not overwrite a later test lane'
u1={
'index.html':'a19a391917fa49611f346fe602d2dabc18645c199e4c3bf58c640aac8ec1ead3',
'core.html':'2e825797a38653b767ef97fff8f84ff2d1e983d034b3beb3d808b2e08cbfa234',
'coi-serviceworker.js':'66ee7d2717242d0530f6fc4089e8d7fbface25b34cc0081130359cea67fff91d',
'version-v118-test.json':'dd3d5ff8d55597ceef333512ce04f2613aa0aaaed5f6ea33ce1b0a50ac487295'}
t=root/'test-photoquality'
assert all(before.get('test-photoquality/'+k)==v for k,v in u1.items())
s={k:(t/k).read_text() for k in u1}
m=json.loads(s['version-v118-test.json']);old=m.copy()
version='1.23.5-test.1'
release='v1235-excel-e1-b3a6abc8ea0d'
shell='v1235-excel-e1-shell-b3a6abc8ea0d'
name='lims-export-v1190-excel-e1.js';component='b3a6abc8ea0d865e9dfa23ecdda37aeef57541f3d0cfea0691e04ceb3e27add8';sri='sha256-'+base64.b64encode(bytes.fromhex(component)).decode()
m.update(version=version,releaseRevision=release,shellRevision=shell,publishedAt='2026-12-30')
# Exporter pin is informational to the update config, and actively checked through SRI in the loader.
m['excelExport']={'file':name,'sha256':component,'bytes':107205,'version':'1.19.0-excel.e1'}
def one(a,old,new): assert a.count(old)==1,(old,a.count(old));return a.replace(old,new,1)
idx=s['index.html']
line=re.search(r'^const current=.*;$',idx,re.M).group(0)
idx=one(idx,line,'const current='+json.dumps(m,ensure_ascii=False,separators=(',',':'))+';')
idx=one(idx,old['shellRevision'],shell)
idx=one(idx,'v1.23.4-test.5-u1 通用识别测试','v1.23.5-test.1 Excel E1 导出测试')
idx=one(idx,'lims-export-v1190-test4.1.js',name)
idx=one(idx,"mod.version==='1.19.0-test.4.1'","mod.version==='1.19.0-excel.e1'")
idx=one(idx,'缺少设备名称或检定组','缺少设备名称或器具类别')
idx=one(idx,"if(window.MingpaiLimsExportV11941?.build)return","if(window.MingpaiLimsExportV11941?.build&&window.MingpaiLimsExportV11941.version==='1.19.0-excel.e1')return")
idx=one(idx,"script.src='https://mingpai-ocr-1387910526.cos.ap-guangzhou.myqcloud.com/assets/"+name+"';","script.src='https://mingpai-ocr-1387910526.cos.ap-guangzhou.myqcloud.com/assets/"+name+"';\n      script.crossOrigin='anonymous';script.integrity='"+sri+"';")
core=s['core.html'].replace(old['shellRevision'],shell)
assert shell in core and old['mainJs'] in core
# Preserve old runtime/OCR and replace only visible test marker and revision.
i=re.search(r'<strong>版本：[^<]*?</strong>',core)
assert i, 'missing version label'
core=one(core,i.group(0),'<strong>版本：v1.23.5-test.1 Excel E1 导出测试版</strong>')
cb=core.encode();sw=s['coi-serviceworker.js']
sw=one(sw,'APP_VERSION="'+old['version']+'"','APP_VERSION="'+version+'"')
sw=one(sw,'mingpai-shell-'+old['releaseRevision'],'mingpai-shell-'+release)
sw=one(sw,'BOUND_CORE_REV="'+old['shellRevision']+'"','BOUND_CORE_REV="'+shell+'"')
sw=one(sw,'BOUND_CORE_BYTES=67722','BOUND_CORE_BYTES='+str(len(cb)))
sw=one(sw,u1['core.html'],H(cb))
new={'index.html':idx,'core.html':core,'coi-serviceworker.js':sw,'version-v118-test.json':json.dumps(m,ensure_ascii=False,indent=2)+'\n'}
assert all(m[k]==old[k] for k in ['mainJs','runtimeFiles','fallbackMainJs','runtimeSha256','rules','rulesVersion','rulesSha256','transportSha256','ortTransport'])
assert re.fullmatch(r'\d+(?:\.\d+){2}(?:-(?:test|rc)(?:\.\d+)+)?',version)
for k,v in new.items():(t/k).write_text(v)
after=scan(root);modified={k:after[k] for k in after if before.get(k)!=after[k]}
assert set(after)==set(before) and set(modified)=={'test-photoquality/'+k for k in u1}
if not preview:
 assert tree(after)=='f73cb0d4472b1c35155f39897916de9584aa52ad3f8a009953183d201fe23e04'
 assert len(after)==632 and {k:after[k] for k in before if k not in modified}=={k:v for k,v in before.items() if k not in modified}
print(json.dumps({'build':'Excel E1 test-only','baseTree':tree(before),'newTree':tree(after),'files':len(after),'unchanged':len(after)-4,'changed':modified},ensure_ascii=False))
