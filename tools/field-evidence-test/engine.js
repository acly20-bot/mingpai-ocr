/* Offline, evidence-based field suggestions. Never writes application data. */
(function(g){
'use strict';
const M='(?:Device\\s+Model(?:\\s*No\\.?)?(?![A-Za-z])|整机型号|产品型号(?:规格)?|型号(?:\\s*[/、，]?\\s*规格)?|规格型号|Modell(?![A-Za-z])|Model(?:\\s*No\\.?)?(?![A-Za-z])|Typ(?:e)?(?![A-Za-z]))';
const N='(?:整机(?:序列号|编号)|产品序列号|生产序列号|出厂编号|出厂号码|序列号|机身号|设备编号|Serial(?:\\s*(?:Number|No\\.?|#))?(?![A-Za-z])|Ser\\.?-?\\s*Nr\\.?|S/?N(?=\\b|[:：])|No\\.(?=\\s|$)|Werk\\s*Nr\\.?)';
const O='(?:REF(?:ERENCE)?|P/N|PN|LOT|BATCH|CAT(?:ALOG)?(?:\\s*NO\\.?)?|标签号码|目录号|部件(?:编号|序列号|型号)|零件(?:编号|序列号|型号)|电池(?:编号|序列号|型号)|注册证(?:编号|号)?|生产许可证(?:编号|号)?|部件号|零件号|生产日期|制造日期|产品名称|联系电话|注册人|生产企业|电源|电压|输入功率|额定电压|Power|Netz|Baujahr|E kin)';
const lbl=new RegExp('^(?:(?:[IV]+\\s+)?'+N+'|'+M+'|'+O+')\\s*[:：.]?\\s*$','i');
const rolePrefix=new RegExp('^(?:'+M+'|'+N+'|'+O+')(?=\\s|[:：]|[0-9]|$)','i');
const other=new RegExp('(?:生产日期|生产序列号|产品名称|注册证编号|产品注册号|使用期限|生产许可证|制造日期|输入功率|额定电压|联系电话|注册人|生产企业|电压|电源|序列号|\\bSN\\b)','i');
const clean=x=>String(x??'').trim().replace(/^[:：]\s*/,'').replace(/\s+/g,' ');
const norm=x=>clean(String(x??'').normalize('NFKC'));
function eligible(v,kind,explicit){
 if(!v||! /^[A-Za-z0-9][A-Za-z0-9 ._/-]{0,62}$/.test(v)||lbl.test(v)||rolePrefix.test(v))return false;
 // Only filter actual electrical-looking strings, not arbitrary letter suffixes in model codes.
 const explicitZeroSerial=kind==='code'&&explicit&&/^0\d{5,}[A-Za-z]$/.test(v);
 if(!explicitZeroSerial&&/^(?:(?:AC|DC)\s*)?\d+(?:\.\d+)?(?:\s*(?:[-~/]|\.\.\.)\s*\d+(?:\.\d+)?)*\s*(?:Hz|rpm|kVA|kV|VA|V|W|Nm|kg|mm|bpm|U\/min|mA|A|L)(?=\b|\d|\/)/i.test(v)||/^IP\d{1,3}$/i.test(v)||/^CE(?:\s*\d+)?$/i.test(v)||/^\d{4}[-/.]\d{1,2}([-/.]\d{1,2})?$/.test(v))return false;
 if(/^\d+$/.test(v)&&!explicit&&v.length<(kind==='code'?5:3))return false;
 if(kind==='code'&&!/\d/.test(v))return false;
 return true;
}
const prefix={model:new RegExp('^(?:'+M+')\\s*[:：]?\\s*(.*)$','i'),code:new RegExp('^(?:(?:[IV]+\\s+)?'+N+')\\s*[:：]?\\s*(.*)$','i')};
const ceNear=(l,i)=>/^\d{4}$/.test(l[i]||'')&&l.slice(Math.max(0,i-4),i).some(x=>/^CE$/i.test(x));
function analyze(input={}){
 const start=typeof performance!=='undefined'?performance.now():Date.now();
 const raw=String(input.raw??'').slice(0,60000);
 const lines=raw.replace(/\\n/g,'\n').split(/\r?\n/).map(norm).filter(Boolean).slice(0,1000);
 const maps={model:new Map(),code:new Map()};
 const wd={inline:8,next:7,prior:3,udi:6,parallel:10,geometry:8,weak:3};
 const ids=new Set(),udiMentions=new Set(),deviceContext=lines.some(l=>/^(?:产品名称|设备名称|生产企业名称|制造商|Device\s+Model|Manufacturer)\s*[:：]/i.test(l));
 function add(k,value,source,i,weight=wd[source]){
  value=norm(value);
  if(!eligible(value,k,source==='inline'||source==='parallel'||source==='geometry'))return;
  const token=k+'\0'+value+'\0'+source+'\0'+i;
  if(ids.has(token))return;ids.add(token);
  let a=maps[k].get(value);if(!a){a=[];maps[k].set(value,a)}a.push({weight,source,index:i});
 }
 const blocked=new Set();
 // A complete table run with year constrains label columns. Don't separately guess across the labels.
 for(let i=0;i+7<lines.length;i++){
  if(/^Werk\s*Nr\.?$/i.test(lines[i])&&/^Baujahr$/i.test(lines[i+1])&&/^Typ$/i.test(lines[i+3])&&/^(?:19|20)\d{2}$/.test(lines[i+5])){
   add('code',lines[i+4],'parallel',i+4);add('model',lines[i+7],'parallel',i+7);
   for(let j=i;j<=i+7;j++)blocked.add(j);
  }
 }
 for(let i=0;i<lines.length;i++){
  const ln=lines[i];
  if(blocked.has(i))continue;
  for(let k of ['model','code']){
   let m=ln.match(prefix[k]); if(!m&&k==='code'&&deviceContext)m=ln.match(/^生产编号\s*[:：]\s*([A-Za-z0-9][A-Za-z0-9._/-]{3,62})\s*$/); if(!m&&k==='code'&&prefix.model.test(ln))m=ln.match(/(?:生产序列号|产品序列号|出厂编号|序列号)\s*[:：]?\s*(.*)$/i);
   if(!m)continue;
   let value=m[1].split(other)[0].trim();
   // Avoid loose prefix matching e.g. Typewriter. Explicit same-line numeric is not CE by default.
   if(value){
    add(k,value,'inline',i,/(产品|出厂)/.test(ln)?9:8);
   }else{
    let found=false;
    for(let off=1;off<=2 && i+off<lines.length;off++){
     const v=lines[i+off];
     if(lbl.test(v)||rolePrefix.test(v))break;
     if(ceNear(lines,i+off)&&k==='model')continue;
     if(eligible(v,k,false)){add(k,v,'next',i+off,off===1?7:5);found=true;break;}
     // Crossing an unrelated line is permitted only for an obvious rejected CE code.
     if(!(k==='model'&&ceNear(lines,i+off)))break;
    }
    if(k==='model'&&!found&&i>0&&!(lbl.test(lines[i+1]||'')&&lbl.test(lines[i+2]||''))&&!blocked.has(i-1)&&!lbl.test(lines[i-1])&&!ceNear(lines,i-1)&&!rolePrefix.test(lines[i-1])&&!maps.code.has(lines[i-1])&&!(i>1&&new RegExp('^(?:'+O+'|'+N+'|'+M+')\\s*[:：]?\\s*$','i').test(lines[i-2])))add(k,lines[i-1],'prior',i-1);
   }
  }
  // A bare AI(21) never creates a positive serial candidate. It can expose a conflict
  // with an explicitly labelled serial; ambiguous component/multi-image text therefore remains review.
  const udiMention=ln.match(/\(21\)\s*([A-Za-z0-9-]{1,40})(?![A-Za-z0-9-])/);
  if(udiMention&&eligible(udiMention[1],'code',true))udiMentions.add(norm(udiMention[1]));
  // A GTIN context is essential; (01) itself is not a serial. Do not concatenate arbitrary lines.
  if(/\(01\)\s*\d{14}/.test(ln)){
   const u=ln.match(/\(21\)\s*([A-Za-z0-9-]{1,40})(?![A-Za-z0-9-])/);
   if(u)add('code',u[1],'udi',i);
  }else if(/^\(21\)/.test(ln)&&lines.slice(Math.max(0,i-3),i).some(x=>/\(01\)\s*\d{14}/.test(x))){
   const u=ln.match(/^\(21\)\s*([A-Za-z0-9-]{1,40})(?![A-Za-z0-9-])/);if(u)add('code',u[1],'udi',i);
  }
  // Shape-only evidence is never eligible as a standalone automatic field selection.
  if(/^[A-Z]{1,5}[A-Z0-9-]{6,35}$/.test(ln)&&/\d/.test(ln)&&!blocked.has(i)&&!(i&&rolePrefix.test(lines[i-1])))add('code',ln,'weak',i);
 }
 // Geometry from same-image OCR only. No projection across unrelated pictures/pages.
 // Require label + candidate to both appear in this raw text, nearby same row or same column,
 // and unique nearest plausible value, with no intervening role label.
 const points=p=>{
  if(!Array.isArray(p)||p.length<4)return null;let z=p.map(q=>Array.isArray(q)?q:[q?.x,q?.y]);if(!z.every(q=>q.length>=2&&Number.isFinite(+q[0])&&Number.isFinite(+q[1])))return null;
  let x=z.map(q=>+q[0]),y=z.map(q=>+q[1]);const l=Math.min(...x),r=Math.max(...x),t=Math.min(...y),b=Math.max(...y);if(r<=l||b<=t)return null;
  return {l,r,t,b,cx:(l+r)/2,cy:(t+b)/2,h:b-t};
 };
 const boxes=Array.isArray(input.boxes)?input.boxes.slice(0,600).map((x,i)=>({i,text:norm(x?.text),rect:points(x?.poly),score:Number(x?.score??1)})).filter(x=>x.rect&&x.score>=.75&&lines.includes(x.text)):[];
 const roleLabel=k=>new RegExp('^'+(k==='model'?M:N)+'\\s*[:：.]?\\s*$','i');
 const med=boxes.map(b=>b.rect.h).sort((a,b)=>a-b);const scale=med[Math.floor(med.length/2)]||0;
 if(scale>0)for(let k of ['model','code'])for(const l of boxes.filter(x=>roleLabel(k).test(x.text))){
  const a=l.rect;
  let neighbors=[];
  for(const v of boxes){
   if(v===l||!eligible(v.text,k,true)||lbl.test(v.text))continue;
   const b=v.rect, dy=b.cy-a.cy, dx=b.l-a.r;
   const row=dx>=-.2*scale&&dx<=8*scale&&Math.abs(dy)<=.45*scale;
   const col=b.t>=a.b-.2*scale&&b.t-a.b<=2.4*scale&&Math.abs(b.cx-a.cx)<=1.8*scale;
   if(!row&&!col)continue;
   const distance=row?Math.max(0,dx)/scale+Math.abs(dy)/scale:1.3+Math.max(0,b.t-a.b)/scale+Math.abs(b.cx-a.cx)/scale;
   const between=boxes.some(q=>q!==l&&q!==v&&lbl.test(q.text)&&(row?Math.abs(q.rect.cy-a.cy)<=.5*scale&&q.rect.cx>a.cx&&q.rect.cx<b.cx:q.rect.cy>a.cy&&q.rect.cy<b.cy&&Math.abs(q.rect.cx-a.cx)<2*scale));
   if(between)continue;
   neighbors.push({distance,v});
  }
  neighbors.sort((x,y)=>x.distance-y.distance);
  if(neighbors.length && (!neighbors[1]||neighbors[1].distance-neighbors[0].distance>=1.1)){
   const v=neighbors[0].v; const existing=maps[k].get(v.text);
   // Require agreement with an independently extracted textual candidate; never use geometry alone to resolve conflict.
   if(existing?.some(e=>!['weak','prior'].includes(e.source)))add(k,v.text,'geometry',l.i);
  }
 }
 // Barcode may corroborate an existing labelled serial or structurally valid UDI (21), never select a bare scan value alone.
 if(Array.isArray(input.barcode))for(const b of input.barcode.slice(0,50)){
  const value=norm(b?.value);
  let u=value.match(/\(01\)\s*\d{14}.*?\(21\)\s*([A-Za-z0-9-]{1,40})/);
  if(u&&eligible(u[1],'code',true))udiMentions.add(norm(u[1]));
  if(u&&maps.code.has(u[1]))add('code',u[1],'udi','barcode',6);
 }
 function rank(k){
  let ans=[];
  for(const [value,es] of maps[k]){
   const explicit=es.filter(e=>!['weak','prior','geometry'].includes(e.source));
   const geometry=es.some(e=>e.source==='geometry');
   let weight=Math.max(...es.filter(e=>e.source!=='geometry').map(e=>e.weight))+Math.min(3,Math.max(0,explicit.length-1)*2);
   if(es.some(e=>e.source==='udi')&&es.some(e=>['inline','next','parallel'].includes(e.source)))weight+=3;
   ans.push({value,es,weight,strong:explicit.length>0,source:explicit.map(e=>e.source).concat(geometry?['geometry']:[]).join('+')|| (es.some(e=>e.source==='prior')?'reverse-adjacency-only':'shape-only')});
  }
  ans.sort((a,b)=>b.weight-a.weight||a.value.localeCompare(b.value));
  return ans;
 }
 function outcome(k,ans){
  const current=clean(input.current?.[k]); const protectedInput=input.protected?.[k],lock=input.locked?.[k];
  const sameEvidence=v=>v===true||typeof v==='string'&&v.trim()!==''&&v===current;
  if(sameEvidence(lock))return {value:current||null,state:'keep',reason:'manual-lock',source:'manual'};
  if(sameEvidence(protectedInput))return {value:current||null,state:'keep',reason:'verified-existing-rule',source:'protected'};
  if(k==='code'&&udiMentions.size){
   const labelled=ans.filter(q=>q.es.some(e=>['inline','next','parallel'].includes(e.source))).map(q=>q.value);
   if(labelled.length&&[...udiMentions].some(v=>labelled.some(x=>x!==v)))return {value:null,state:'review',reason:'explicit-serial-udi-conflict',source:'conflict'};
  }
  const a=ans[0],b=ans[1];
  if(!a || !a.strong || a.weight<5)return {value:a&&(!b||a.weight>b.weight)?a.value:null,state:a?'review':'manual',reason:a?(a.source==='reverse-adjacency-only'?'weak-reverse-adjacency':'weak-unlabelled-candidate'):'no-field-evidence',source:a?.source||'none'};
  if(b?.strong&&a.weight-b.weight<2)return {value:null,state:'review',reason:'competing-role-evidence',source:'conflict'};
  if(current&&a.value===norm(current))return {value:current,state:'keep',reason:'current-has-field-evidence',source:a.source};
  return {value:a.value,state:'suggest',reason:'field-evidence',source:a.source};
 }
 const m=rank('model'),c=rank('code');
 const model=outcome('model',m),code=outcome('code',c);
 // Don't invent a cross-role duplicate; when both have independent field labels they may be identical.
 if(model.value&&model.value===code.value&&model.state==='suggest'&&code.state==='suggest'){
  const has=a=>a?.es.some(e=>['inline','next','parallel'].includes(e.source));
  if(!has(m[0])||!has(c[0])){
   if(!has(m[0]))Object.assign(model,{value:null,state:'review',reason:'cross-field-ambiguity'});
   if(!has(c[0]))Object.assign(code,{value:null,state:'review',reason:'cross-field-ambiguity'});
  }
 }
 return {model,code,meta:{ms:(typeof performance!=='undefined'?performance.now():Date.now())-start,lines:lines.length,boxes:boxes.length}};
}
g.MPFieldEngine=Object.freeze({analyze});
})(globalThis);
