"""Presentation-only temperature/humidity formatting; baseline E3h required."""
import hashlib,json,re,sys
from pathlib import Path
root=Path(sys.argv[1]); h=lambda b:hashlib.sha256(b).hexdigest()
scan=lambda:{p.relative_to(root).as_posix():h(p.read_bytes()) for p in root.rglob('*') if p.is_file()}
before=scan(); assert len(before)==632
pins={line.split('  ',1)[1].removeprefix('./'):line.split('  ',1)[0] for line in (Path(__file__).parent/'formal-e3h-sha256.txt').read_text().splitlines()}
assert before==pins,'Requires exact accepted E3h files'
def one(a,o,n):
    assert a.count(o)==1,(o,a.count(o));return a.replace(o,n,1)
changed=set()
for lane in (root,root/'test-photoquality'):
    files={k:(lane/k).read_text() for k in ('index.html','core.html','coi-serviceworker.js','version-v118-test.json')}
    m=json.loads(files['version-v118-test.json']);old=m.copy()
    formal=lane==root
    # Same major/minor release; bump shell revision and app patch for clear cache transition.
    m.update(version='1.23.7' if formal else '1.23.7-test.1',releaseRevision='v1237-env-int-'+('formal' if formal else 'test')+'-r1-rules-r17',shellRevision='v1237-env-int-'+('formal' if formal else 'test')+'-shell-r1-rules-r17',publishedAt='2027-01-01')
    idx=files['index.html']; core=files['core.html']; sw=files['coi-serviceworker.js']
    idx=one(idx,re.search(r'^const current=.*;$',idx,re.M).group(0),'const current='+json.dumps(m,ensure_ascii=False,separators=(',',':'))+';')
    idx=one(idx,old['shellRevision'],m['shellRevision']);core=core.replace(old['shellRevision'],m['shellRevision'])
    oldlabel='v1.23.6 正式版' if formal else 'v1.23.5-test.6 Excel E3 完成日期测试'
    newlabel='v1.23.7 正式版' if formal else 'v1.23.7-test.1 温湿度显示测试'
    idx=one(idx,oldlabel,newlabel);core=one(core,oldlabel,newlabel)
    # Strip only entirely zero fractional portions; no parsing/rounding of existing manual fractions or blanks.
    helper=r"function envIntegerText(v){return String(v??'').replace(/^([+-]?\d+)\.0+$/,'$1')}"
    idx=one(idx,'  function validWeather(w)', '  '+helper+'\n  function validWeather(w)')
    idx=idx.replace('Number(currentWeather.temperature).toFixed(1)','envIntegerText(Number(currentWeather.temperature).toFixed(1))')
    idx=one(idx,'${(+w.temperature).toFixed(1)}℃','${envIntegerText((+w.temperature).toFixed(1))}℃')
    idx=one(idx,'const value=String(draft[k]).trim(),num=numeric(value);','const value=envIntegerText(String(draft[k]).trim()),num=numeric(value);')
    idx=one(idx,'input.value=out[k];','input.value=envIntegerText(out[k]);')
    idx=one(idx,'ti.value=showT;','ti.value=envIntegerText(showT);');idx=one(idx,'hi.value=showH;','hi.value=envIntegerText(showH);')
    # Only normalize temporary export rows, never the existing persistent records or sync receipts.
    idx=one(idx,'const mod=await loadLimsExport(),blob=mod.build(rows);','const mod=await loadLimsExport(),blob=mod.build(rows.map(r=>({...r,temperature:envIntegerText(r.temperature),humidity:envIntegerText(r.humidity)})));')
    # Existing batch dialog is inserted after defaults are set. Normalize its two values once at insertion, and on committed change.
    anchor='  loadWeatherCache(); installWeatherChip(); refreshWeather(false);'
    batch="""  const normalizeBatchEnvironment=dialog=>{
    if(dialog.dataset.envIntegerBound)return;
    dialog.dataset.envIntegerBound='1';
    for(const input of dialog.querySelectorAll('input[data-key=temperature],input[data-key=humidity]')){
      const normalize=()=>{input.value=envIntegerText(input.value)};
      normalize();input.addEventListener('change',normalize,true);
    }
  };
  const envBatchObserver=new MutationObserver(changes=>{
    for(const change of changes)for(const node of change.addedNodes){
      if(node.nodeType===1&&node.id==='v12133BatchDialog')normalizeBatchEnvironment(node);
    }
  });
  envBatchObserver.observe(d.body,{childList:true});
  const openedBatch=d.getElementById('v12133BatchDialog');if(openedBatch)normalizeBatchEnvironment(openedBatch);
"""
    idx=one(idx,anchor,batch+anchor)
    cb=core.encode();sw=one(sw,'APP_VERSION="'+old['version']+'"','APP_VERSION="'+m['version']+'"');sw=one(sw,'mingpai-shell-'+old['releaseRevision'],'mingpai-shell-'+m['releaseRevision']);sw=one(sw,'BOUND_CORE_REV="'+old['shellRevision']+'"','BOUND_CORE_REV="'+m['shellRevision']+'"');sw=one(sw,'BOUND_CORE_BYTES='+str(len(files['core.html'].encode())),'BOUND_CORE_BYTES='+str(len(cb)));sw=one(sw,h(files['core.html'].encode()),h(cb))
    for k,v in {'index.html':idx,'core.html':core,'coi-serviceworker.js':sw,'version-v118-test.json':json.dumps(m,ensure_ascii=False,indent=2)+'\n'}.items():
        (lane/k).write_text(v);changed.add((lane/k).relative_to(root).as_posix())
after=scan();assert set(after)==set(before) and {k for k in after if before[k]!=after[k]}==changed
print('PASS 632 files, 8 shell changes only; 624 exact unchanged')
