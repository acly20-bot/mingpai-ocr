#!/usr/bin/env python3
"""Offline test-only source transformation; exact accepted runtime required."""
import argparse, hashlib, pathlib, re
PIN='031bcd5b564a8da3644820406e3e664f70cad090e6fa76e698c8335eb253c9fb'
a=argparse.ArgumentParser()
a.add_argument('--input',required=True,type=pathlib.Path)
a.add_argument('--output',required=True,type=pathlib.Path)
v=a.parse_args()
raw=v.input.read_bytes()
assert hashlib.sha256(raw).hexdigest()==PIN,'Unexpected baseline runtime'
s=raw.decode()
def replace(a,b):
 global s
 assert s.count(a)==1,(a[:120],s.count(a))
 s=s.replace(a,b,1)
bridge=r'''
// Test-only observability. No record writes, no OCR, no network, no persistent state.
const mpFC=(()=>{
 const byBlob=new WeakMap(), byRec=new WeakMap(), activeIds=new Map(), published=new Map();
 const keys=['model','code'], norm=x=>String(x??'').trim(), eq=(a,b)=>norm(a)===norm(b);
 const cleanRaw=x=>norm(x);
 function safely(f){try{return f()}catch{return undefined}}
 function begin(blob,r){return safely(()=>{
  const id=String(r?.id??'');if(!id)return;
  published.delete(id);const t={id,r,blob,stage:'main',bad:false,items:null,main:'',proof:{},conflict:false};
  byRec.set(r,t);const same=activeIds.get(id);if(same){same.bad=true;t.bad=true}activeIds.set(id,t);
  if(blob&&typeof blob==='object'){const current=byBlob.get(blob);if(current){current.bad=true;t.bad=true}byBlob.set(blob,t)}
  return t
 })}
 function capture(blob,d,x){safely(()=>{
  const t=blob&&byBlob.get(blob);if(!t||t.stage!=='main'||t.bad)return;
  if(t.items||!Array.isArray(d?.items)||!cleanRaw(x)){t.bad=true;t.items=null;return}
  if(d.items.length>800){t.bad=true;return}
  const rows=d.items.filter(q=>norm(q?.text));
  const items=rows.map(q=>({text:norm(q.text),poly:Array.isArray(q.poly)?q.poly.map(p=>Array.isArray(p)?p.slice(0,2).map(Number):[NaN,NaN]):[],score:Number(q.score)}));
  const valid=p=>Array.isArray(p)&&p.length===4&&p.every(q=>q.length===2&&q.every(Number.isFinite));
  if(!items.length||items.some(q=>!valid(q.poly)||!Number.isFinite(q.score))||items.map(q=>q.text).join('\n')!==cleanRaw(x)){t.bad=true;return}
  t.items=items;t.main=cleanRaw(x)
 })}
 function stage(t,raw,engine){safely(()=>{
  if(!t)return;t.stage='finish';t.raw=cleanRaw(raw);
  if(!/PaddleOCR/i.test(String(engine))||t.bad||t.main!==t.raw)t.items=null
 })}
 function mark(r,k,value,kind){safely(()=>{
  const t=byRec.get(r);if(t&&keys.includes(k)&&norm(value))t.proof[k]={value:norm(value),kind:String(kind||'existing-rule')}
 })}
 function field(r,k,kind){
  // Preserve exact assignment semantics; only the actual branch that writes a field is marked.
  return Object.defineProperty({},k,{set(value){r[k]=value;mark(r,k,value,kind)}})
 }
 function narrow(r,fix){safely(()=>{for(const k of keys)if(norm(fix?.[k]))mark(r,k,fix[k],'existing-narrow')})}
 function merged(r,k,value){mark(r,k,value,'supplement-resolved')}
 function persistedMerge(r,k,value){safely(()=>{
  if(!keys.includes(k)||!norm(value))return;const id=String(r?.id??'');if(!id)return;
  const active=activeIds.get(id);if(active){mark(active.r,k,value,'supplement-transaction');return}
  const raw=cleanRaw(r.raw);if(!raw||!eq(r[k],value))return;
  const cur={model:norm(r.model),code:norm(r.code)},prev=published.get(id),protectedValues={};
  if(prev?.raw===raw)for(const field of keys)if(prev.protected[field]&&eq(prev.protected[field],cur[field]))protectedValues[field]=cur[field];
  protectedValues[k]=norm(value);published.set(id,{raw,current:cur,protected:protectedValues,boxes:[],at:Date.now()});
  while(published.size>50)published.delete(published.keys().next().value)
 })}
 function updatedRaw(r,prior){safely(()=>{
  const id=String(r?.id??''),p=published.get(id);if(!p||p.raw!==cleanRaw(prior)||mp53MainRaw(prior)!==mp53MainRaw(r.raw)){published.delete(id);return}
  const current={model:norm(r.model),code:norm(r.code)},protectedValues={};
  for(const k of keys)if(p.protected[k]&&eq(current[k],p.protected[k]))protectedValues[k]=current[k];
  published.set(id,{raw:cleanRaw(r.raw),current,protected:protectedValues,boxes:[],at:Date.now()})
 })}
 function commit(t,r,photos){safely(()=>{
  if(!t||byRec.get(r)!==t||activeIds.get(t.id)!==t)return;
  const raw=cleanRaw(r.raw),current={model:norm(r.model),code:norm(r.code)};
  if(!raw||r.queueFailed||r.error)return;
  const protectedValues={};for(const k of keys){const p=t.proof[k];if(p&&eq(p.value,current[k]))protectedValues[k]=p.value}
  if(photos?.length||raw!==t.raw||t.conflict)t.items=null;
  published.delete(t.id);published.set(t.id,{raw,current,protected:protectedValues,boxes:t.items||[],at:Date.now()});
  while(published.size>50)published.delete(published.keys().next().value)
 })}
 function end(t){safely(()=>{if(!t)return;if(t.blob&&byBlob.get(t.blob)===t)byBlob.delete(t.blob);if(byRec.get(t.r)===t)byRec.delete(t.r);if(activeIds.get(t.id)===t)activeIds.delete(t.id);t.items=null;t.stage='ended'})}
 function read(id){return safely(()=>{
  const visible=[...document.querySelectorAll('#recordList article.card')];
  let actual=id==null||id===''?null:String(id);
  const identify=c=>String(c.dataset.recordId||c.querySelector('[data-id]')?.dataset.id||'');
  const preview=document.getElementById('v155ImagePreview'), previewId=preview?String(v155PreviewState?.record?.id??''):'';
  if(actual===null){if(previewId)actual=previewId;else if(visible.length===1)actual=identify(visible[0]);else return null;}
  if(!actual||!(visible.some(c=>identify(c)===actual)||previewId===actual))return null;
  const r=v.find(q=>String(q.id)===actual);if(!r||activeIds.has(actual)||byRec.has(r)||r.queueFailed||String(r.error||'').trim())return null;
  const raw=cleanRaw(r.raw);if(!raw)return null;
  const current={model:norm(r.model),code:norm(r.code)},locked={},protectedValues={};
  for(const k of keys){if(mp4Manual(r,k))locked[k]=current[k]}
  const t=published.get(actual);let boxes=[];
  if(t&&t.raw===raw&&Date.now()-t.at<30*60*1000){
   for(const k of keys)if(t.protected[k]&&eq(t.protected[k],current[k]))protectedValues[k]=current[k];
   if(keys.every(k=>eq(t.current[k],current[k]))&&!(preview&&preview.querySelector('.qr-actions[data-mp-photo="supplement"]')))boxes=t.boxes.map(q=>({text:q.text,poly:q.poly.map(p=>p.slice()),score:q.score}))
  }
  return {recordId:actual,raw,current,locked,protected:protectedValues,boxes}
 })??null}
 return {begin,capture,stage,mark,field,narrow,merged,persistedMerge,updatedRaw,commit,end,read}
})();
window.MPFieldCapture=Object.freeze({read:mpFC.read});
'''
# This declaration is placed before the first ordinary text-field entry. The read closure
# resolves the UI list v when called, after module initialization.
replace('function cI(i,N,U){const h=',bridge+'\nfunction cI(i,N,U){const h=')
# Capture only within the same original blob argument; never issue another inference.
replace('if(!x.trim()){phase="empty";throw new Error("PaddleOCR 完成但没有识别到文字，请调整照片角度或裁剪铭牌区域后重试。");}', 'if(!x.trim()){phase="empty";throw new Error("PaddleOCR 完成但没有识别到文字，请调整照片角度或裁剪铭牌区域后重试。");}mpFC.capture(i,d,x);')
replace('async function Hg(i,N,U,h=null){MA=', 'async function Hg(i,N,U,h=null){const mpFCT=mpFC.begin(i,N);MA=')
replace('const finish=async(raw,engine,diag)=>{const supplementCanRepair=', 'const finish=async(raw,engine,diag)=>{mpFC.stage(mpFCT,raw,engine);const supplementCanRepair=')
replace('if(diag)adaptiveLastSaveV117({...diag,at:Date.now()});return!0};','if(diag)adaptiveLastSaveV117({...diag,at:Date.now()});mpFC.commit(mpFCT,N,photos);return!0};')
replace('await PA(N);return!1}}\n// v1.20.1-test.1:', 'await PA(N);return!1}finally{mpFC.end(mpFCT)}}\n// v1.20.1-test.1:')
# Explicitly matched external rules only: guard and generic candidates before this loop are not protected.
i=s.index('async function v1174ApplyExternalRules(rec)');j=s.index('let fieldBarDecoder;',i)
t=s[i:j]
assert t.count('rec[k]=String(set[k]).trim()')==1
t=t.replace('rec[k]=String(set[k]).trim()','mpFC.field(rec,k,"external-rule")[k]=String(set[k]).trim()')
assert t.count('if(m)rec.code=String(m[1]||m[0]).trim()')==1
t=t.replace('if(m)rec.code=String(m[1]||m[0]).trim()','if(m)mpFC.field(rec,"code","external-rule").code=String(m[1]||m[0]).trim()')
t=t.replace('if(m)rec[field]=String(m[1]||m[0])','if(m)mpFC.field(rec,field,"external-rule")[field]=String(m[1]||m[0])')
t=t.replace('rec.model="Shangrila515"','mpFC.field(rec,"model","existing-narrow").model="Shangrila515"')
s=s[:i]+t+s[j:]
# Narrow corrections in v10 after initial generic explicit SN and CE checks.
i=s.index('// Covidien',s.index('function v10Correct(r)'));j=s.index('function v10Score',i)
t=s[i:j]
# Exclude generic blanking and generic explicit2. All other branches are
# pre-existing field-specific device/label rules; no new device-specific serial lists.
t,count=re.subn(r'\br\.(model|code)\s*=(?!=)(?!\s*(?:""|explicit2\b))',lambda m:'mpFC.field(r,"'+m[1]+'","existing-narrow").'+m[1]+'=',t)
assert count>100,count
s=s[:i]+t+s[j:]
replace('const assign=(key,val)=>{if(val&&rec[key]!==val){rec[key]=val;return true}return false};','const assign=(key,val)=>{if(val){mpFC.mark(rec,key,val,"existing-narrow");if(rec[key]!==val){rec[key]=val;return true}}return false};')
replace('Object.assign(rec,proposeNameplateFix(rec,rec.raw).proposed);','{const mpF=proposeNameplateFix(rec,rec.raw).proposed;mpFC.narrow(rec,mpF);Object.assign(rec,mpF);}')
replace('const fix=proposeNameplateFix(N,raw);for(const','const fix=proposeNameplateFix(N,raw);mpFC.narrow(N,fix.proposed);for(const')
replace('rec[k]=vals[0];rec.classifyNote=', 'rec[k]=vals[0];mpFC.merged(rec,k,vals[0]);rec.classifyNote=')
replace('for(const a of updated.applied)r[a.field]=updated.next[a.field];','for(const a of updated.applied){r[a.field]=updated.next[a.field];mpFC.persistedMerge(r,a.field,updated.next[a.field])}')
i=s.index('async function mp4SaveField(rec,k,value,manual=false,fieldBarcode=null)');j=s.index('async function mp4MergeExisting',i)
t=s[i:j]
assert t.count('const current=v.find(x=>x.id===rec.id);')==1
t=t.replace('const current=v.find(x=>x.id===rec.id);','if(!manual)mpFC.persistedMerge(rec,k,updated[k]);const current=v.find(x=>x.id===rec.id);')
s=s[:i]+t+s[j:]
replace('r.raw=updated.raw;r.status=updated.status;r.syncStatus=updated.syncStatus;r.v121ClearFields=updated.v121ClearFields','{const mpPrev=r.raw;r.raw=updated.raw;mpFC.updatedRaw(r,mpPrev)}r.status=updated.status;r.syncStatus=updated.syncStatus;r.v121ClearFields=updated.v121ClearFields')
v.output.parent.mkdir(parents=True,exist_ok=True)
with v.output.open('xb') as f:f.write(s.encode())
print('Instrumented exact accepted source; output SHA256',hashlib.sha256(s.encode()).hexdigest(),'narrow assignments',count)
