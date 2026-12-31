(()=>{
'use strict';
const BUILD='E1-D2',SYNC='https://1387910526-0eai63d9rp.ap-guangzhou.tencentscf.com', MAX=10;
const labels=['sending','held','legacy-hold'];
function getKey(){try{return (document.getElementById('syncSharedKey')?.value||localStorage.getItem('mingpai-feishu-sync-key')||localStorage.getItem('mingpai-tencent-sync-key')||'').trim()}catch{return ''}}
function readHeld(){return new Promise((resolve,reject)=>{let db;const req=indexedDB.open('mingpai-free-v1');req.onupgradeneeded=()=>req.transaction.abort();req.onerror=()=>reject(Error('db_unavailable'));req.onblocked=()=>reject(Error('db_blocked'));req.onsuccess=()=>{db=req.result;let rows=[],omitted=0;try{const tx=db.transaction('records','readonly'),q=tx.objectStore('records').openCursor();q.onsuccess=()=>{const c=q.result;if(!c)return;const r=c.value,s=r.vR6;if(r.status==='confirmed'&&labels.includes(s?.phase)){if(rows.length<MAX)rows.push({storeKey:c.primaryKey,localId:String(r.id),hasRemote:!!(r.feishuRecordId||r.remoteRecordId),phase:s.phase,keyHash:s.keyHash,attempt:s.attempt,ticket:s.ticket,preparedRoute:s.preparedRoute,payload:s.payload,repair:s.repair});else omitted++}c.continue()};tx.oncomplete=()=>{db.close();resolve({rows,omitted})};tx.onerror=tx.onabort=()=>{db.close();reject(Error('db_read_error'))}}catch{db.close();reject(Error('db_store_missing'))}}})}
function code(v){return ['REMOTE_READ_FAILED','READ_DEADLINE','WRITE_PAUSED','OP_IN_PROGRESS','INVALID_TICKET','ROUTE_UPGRADE_REQUIRED','ROUTE_MISMATCH','INVALID_ROUTE','AUTH_REQUIRED','BAD_REQUEST','TOKEN_EXPIRED','TICKET_EXPIRED','ROUTE_INVALID','ROUTE_MISMATCH','ROUTE_TICKET_EXPIRED','D3_NOT_AGED_CREATE','D3_IDENTITY_INCOMPLETE','D3_SCHEMA','D3_INCOMPLETE','D3_CONFIRM_REQUIRED','D3_PROOF_EXPIRED','D3_ALREADY_ATTEMPTED','D3_RECOVERY_GUARD_FULL','DIRECTORY_CHANGED','COUNT_INVALID','FIELD_SCHEMA','FIELDS_INCOMPLETE'].includes(v)?v:(v?'other':'none')}
async function fingerprint(k){return [...new Uint8Array(await crypto.subtle.digest('SHA-256',new TextEncoder().encode(k)))].map(x=>x.toString(16).padStart(2,'0')).join('')}
function compare(o,s){const recOK=typeof o.recordId==='string'&&/^rec[A-Za-z0-9]{3,61}$/.test(o.recordId);let rowMatch;if(s.repair)rowMatch=recOK&&o.repair===true&&o.oldRecordId===s.repair.oldRecordId&&o.oldRoute===s.repair.oldRoute&&s.payload.feishuRecordId===s.repair.oldRecordId&&o.recordId!==s.repair.oldRecordId;else rowMatch=recOK&&o.repair!==true&&(!s.payload.feishuRecordId||o.recordId===s.payload.feishuRecordId);const checks={confirmed:o.state==='confirmed',verified:o.verified===true,route:o.route===s.preparedRoute,attempt:o.attempt===s.attempt,id:o.id===s.payload.id,payload:JSON.stringify(o.payload)===JSON.stringify(s.payload),row:rowMatch};return {state:['confirmed','unknown','pending','not_found','mismatch'].includes(o.state)?o.state:'other',serverCode:code(o.code),recordIdPresent:recOK,checks,allMatch:Object.values(checks).every(Boolean)}}
async function lookup(s,key,kh){const result={phase:s.phase,complete:!!(s.ticket&&s.payload&&s.attempt&&s.preparedRoute),keyMatches:!!s.keyHash&&s.keyHash===kh};if(!result.complete||!result.keyMatches||!['sending','held'].includes(s.phase))return {...result,status:'not_queried'};const start=performance.now(),ac=new AbortController(),timer=setTimeout(()=>ac.abort(),30000);try{const r=await fetch(SYNC+'/route-receipt',{method:'POST',headers:{'Content-Type':'application/json','X-Mingpai-Key':key},body:JSON.stringify({record:s.payload,routeAttempt:s.attempt,ticket:s.ticket,diagnostic:BUILD}),signal:ac.signal,redirect:'error',cache:'no-store'});result.http=r.status;let o;try{o=await r.json()}catch{return {...result,status:'non_json'}};if(!o||typeof o!=='object')return {...result,status:'non_json'};if(!r.ok||o.ok===false)return {...result,status:'http_or_service_error',serverCode:code(o.code)};const d=o.diagnostic;const detail=d?.build===BUILD&&typeof d.rowFound==='boolean'&&typeof d.markerFields==='boolean'&&Number.isInteger(d.expectedFieldCount)&&Array.isArray(d.mismatchFields)?{rowFound:d.rowFound,markerFields:d.markerFields,lookupMode:['repair_marker','existing_id','original_marker'].includes(d.lookupMode)?d.lookupMode:'other',expectedFieldCount:d.expectedFieldCount,mismatchFields:d.mismatchFields.filter(x=>typeof x==='string'&&/^[\p{L}\p{N} _（）()%·℃°-]{1,32}$/u.test(x)).slice(0,40),ticketAgeBucket:['over_5m','within_5m'].includes(d.ticketAgeBucket)?d.ticketAgeBucket:'unknown'}:null;return {...result,status:'receipt_read',...compare(o,s),serverDetail:detail||'unsupported'};}catch(e){return {...result,status:e?.name==='AbortError'?'timeout':'network_error'}}finally{clearTimeout(timer);result.elapsedMs=Math.round(performance.now()-start)}}
let busy=false;const box=document.createElement('section');box.id='mp-receipt-diag';box.style.cssText='margin:8px 0;padding:10px;border:1px solid #b5d9d2;border-radius:10px;background:#edf9f6';const button=document.createElement('button');button.type='button';button.className='btn light';button.textContent='只读同步回执诊断 D2';button.style.width='100%';const info=document.createElement('div');info.textContent='只核对待回执记录，不新增、不更新、不清理。';info.style.cssText='font-size:12px;margin-top:6px;color:#255a50';const out=document.createElement('textarea');out.hidden=true;out.readOnly=true;out.style.cssText='width:100%;min-height:220px;font:12px monospace;box-sizing:border-box;margin-top:8px;white-space:pre-wrap';const copy=document.createElement('button');copy.type='button';copy.textContent='复制匿名诊断';copy.hidden=true;copy.className='btn light';copy.onclick=async()=>{try{await navigator.clipboard.writeText(out.value);info.textContent='匿名诊断已复制。'}catch{out.focus();out.select();info.textContent='请长按复制匿名诊断内容。'}};box.append(button,info,out,copy);const where=document.getElementById('recordList');if(!where)return;where.before(box);
button.onclick=async()=>{if(busy)return;busy=true;button.disabled=true;info.textContent='正在只读查询，最多10条，每条最多30秒…';out.hidden=true;copy.hidden=true;const report={build:BUILD,readOnly:true,results:[]};try{let key=getKey();if(!key){report.stop='key_missing'}else{const kh=await fingerprint(key), found=await readHeld();report.held=found.rows.length;report.omitted=found.omitted;for(let i=0;i<found.rows.length;i++){info.textContent=`正在只读查询第 ${i+1}/${found.rows.length} 条…`;const t=performance.now();report.results.push({ordinal:i+1,...await lookup(found.rows[i],key,kh),elapsedMs:Math.round(performance.now()-t)})}key=''}}catch(e){report.stop=['db_unavailable','db_blocked','db_read_error','db_store_missing'].includes(e?.message)?e.message:'diagnostic_error'}finally{out.value=JSON.stringify(report,null,2);out.hidden=false;copy.hidden=false;info.textContent='诊断完成。请复制匿名诊断或截图；不代表已同步。';button.disabled=false;busy=false}};
// D3 deliberately does not mutate IndexedDB or issue ordinary /sync.
const RECOVERY='E1-D3';
const recover=document.createElement('button');recover.type='button';recover.className='btn primary';recover.textContent='安全补传待核对记录 D3';recover.style.cssText='width:100%;margin-top:8px';
box.insertBefore(recover,info);
const valid=s=>s.phase==='held'&&!s.repair&&!s.hasRemote&&s.localId===s.payload?.id&&!s.payload?.feishuRecordId&&s.keyHash&&s.attempt&&s.ticket&&s.preparedRoute;
function same(a,b){return !!a&&valid(a)&&a.keyHash===b.keyHash&&a.attempt===b.attempt&&a.ticket===b.ticket&&a.preparedRoute===b.preparedRoute&&JSON.stringify(a.payload)===JSON.stringify(b.payload)}
function readLocal(s){return new Promise((resolve,reject)=>{const q=indexedDB.open('mingpai-free-v1');q.onupgradeneeded=()=>q.transaction.abort();q.onerror=()=>reject(Error('db_unavailable'));q.onsuccess=()=>{const db=q.result;try{const tx=db.transaction('records','readonly'),req=tx.objectStore('records').get(s.storeKey);tx.oncomplete=()=>{db.close();resolve(req.result)};tx.onerror=tx.onabort=()=>{db.close();reject(Error('db_read_error'))}}catch(e){db.close();reject(e)}}})}
async function current(s){const r=await readLocal(s);if(!r||r.status!=='confirmed')return null;const v=r.vR6;return {storeKey:s.storeKey,localId:String(r.id),hasRemote:!!(r.feishuRecordId||r.remoteRecordId),phase:v?.phase,keyHash:v?.keyHash,attempt:v?.attempt,ticket:v?.ticket,preparedRoute:v?.preparedRoute,payload:v?.payload,repair:v?.repair}}
async function post(path,body,key){const ac=new AbortController(),timer=setTimeout(()=>ac.abort(),30000);try{const r=await fetch(SYNC+path,{method:'POST',headers:{'Content-Type':'application/json','X-Mingpai-Key':key},body:JSON.stringify(body),signal:ac.signal,redirect:'error',cache:'no-store'});const o=await r.json();if(!r.ok||o?.ok!==true)return {state:'service_error',http:r.status,serverCode:code(o?.code)};return o}catch(e){return {state:e?.name==='AbortError'?'timeout':'network_error'}}finally{clearTimeout(timer)}}
const bodyFor=s=>({record:s.payload,routeAttempt:s.attempt,ticket:s.ticket,recovery:RECOVERY});
const safeState=v=>['ready','already_confirmed','manual_review','target_full','write_unknown','sent_check_receipt','service_error','timeout','network_error'].includes(v)?v:'other';
async function checkNative(s,key){
 const o=await post('/route-receipt',bodyFor(s),key);
 if(!compare(o,s).allMatch)return 'held_receipt_unconfirmed';
 if(!same(await current(s),s))return 'native_state_changed_check_list';
 const hits=[...document.querySelectorAll('button[data-action="sync"]')].filter(b=>b.dataset.id===s.localId&&b.textContent.trim()==='核对飞书原记录'&&!b.disabled&&b.getClientRects().length);
 if(hits.length!==1)return 'verified_click_original_receipt';
 hits[0].click();
 for(let i=0;i<30;i++){await new Promise(a=>setTimeout(a,200));const r=await readLocal(s);if(r?.vR6?.phase==='done'&&r.syncStatus==='synced'&&r.feishuRecordId===o.recordId)return 'native_receipt_reconciled';if(r?.vR6?.phase==='done'&&r.syncStatus==='pending'&&r.feishuRecordId===o.recordId)return 'native_receipt_local_edit_pending';if(!same(await current(s),s))return 'native_state_changed_check_list'}
 return 'verified_click_original_receipt';
}
async function oneRecovery(s,key,kh){
 if(!valid(s)||s.keyHash!==kh)return {state:'not_eligible'};
 if(!same(await current(s),s)||getKey()!==key)return {state:'local_changed'};
 const guard='mingpai-d3-once-'+await fingerprint(s.ticket+'|'+s.attempt+'|'+s.localId);
 const attempt=async()=>{
  let old;try{old=localStorage.getItem(guard)}catch{return {state:'guard_unavailable'}}
  if(old)return {state:'previous_attempt',receipt:await checkNative(s,key)};
  const scan=await post('/route-recovery-scan',bodyFor(s),key);
  const result={scan:safeState(scan.state)};if(scan.serverCode)result.scanCode=scan.serverCode;if(scan.http)result.scanHttp=scan.http;
  for(const k of ['tablesChecked','candidatesRead','exactMarkers','sameDayConflicts'])if(Number.isSafeInteger(scan[k]))result[k]=scan[k];
  if(scan.state==='already_confirmed')return {...result,state:'already_confirmed',receipt:await checkNative(s,key)};
  if(scan.state!=='ready'||typeof scan.proof!=='string'||!scan.proof||scan.tablesChecked<1||scan.exactMarkers!==0||scan.sameDayConflicts!==0)return {...result,state:'not_sent'};
  if(!same(await current(s),s)||getKey()!==key)return {...result,state:'local_changed'};
  // Persist the guard before dispatch. A crash or ambiguous response can only
  // lead to read-only receipt checks; never clear it automatically.
  const nonce=crypto.randomUUID?.()||String(Date.now())+'-'+Math.random();
  try{if(localStorage.getItem(guard))return {...result,state:'previous_attempt'};localStorage.setItem(guard,nonce);await new Promise(a=>setTimeout(a,60));if(localStorage.getItem(guard)!==nonce)return {...result,state:'previous_attempt'}}catch{return {...result,state:'guard_unavailable'}}
  if(!same(await current(s),s)||getKey()!==key)return {...result,state:'local_changed_no_send'};
  const sent=await post('/route-recovery-execute',{...bodyFor(s),proof:scan.proof,confirm:'recover-original-once'},key);
  return {...result,state:safeState(sent.state),...(sent.serverCode?{executeCode:sent.serverCode}:{}),...(sent.http?{executeHttp:sent.http}:{}),receipt:await checkNative(s,key)};
 };
 if(navigator.locks?.request)return navigator.locks.request(guard,{ifAvailable:true},lock=>lock?attempt():{state:'another_tab_busy'});
 return attempt();
}
recover.onclick=async()=>{
 if(busy)return;
 busy=true;button.disabled=recover.disabled=true;out.hidden=true;copy.hidden=true;
 const report={build:RECOVERY,readOnly:false,results:[]};
 try{const key=getKey();if(!key){report.stop='key_missing';return}const kh=await fingerprint(key),found=await readHeld();const eligible=found.rows.filter(s=>valid(s)&&s.keyHash===kh);
  report.eligible=eligible.length;report.omitted=found.omitted;
  if(!eligible.length){report.stop='no_eligible_held';return}
  if(!confirm('将对 '+eligible.length+' 条待核对记录按原备份ID和编号查重，仅同一检定日期的相同编号作为冲突。确认无重复才补传一次到原表；结果不明不会重复发送。是否继续？')){report.stop='cancelled';return}
  for(let i=0;i<eligible.length;i++){info.textContent='正在核对并安全补传第 '+(i+1)+'/'+eligible.length+' 条…';const start=performance.now();report.results.push({ordinal:i+1,...await oneRecovery(eligible[i],key,kh),elapsedMs:Math.round(performance.now()-start)})}
 }catch{report.stop='recovery_error'}finally{out.value=JSON.stringify(report,null,2);out.hidden=false;copy.hidden=false;info.textContent='处理完成。请查看待同步条数；未确认的记录仍保留，请勿重新新增。';button.disabled=recover.disabled=false;busy=false}
};
})();
