// Isolated test: field-scoped evidence on the original OCR pass; no I/O and no persistent flags.
const mpP1=(()=>{
 const fields=['model','code'],ctx=new WeakMap();
 const norm=v=>String(v??'').normalize('NFKC').replace(/[‐‑‒–—−]/g,'-').replace(/[ \t]+/g,' ').trim();
 const fold=v=>norm(v).toUpperCase(); // never parse a number: leading zeros and I/1 survive
 const md=String.raw`(?:规\s*格\s*[、/,]?\s*型\s*号|(?:产\s*品|设\s*备|仪\s*器|整\s*机)?\s*型\s*号(?:\s*[、/,及]?\s*规\s*格)?|M[O0]DE[LI1](?:\s*(?:NUMBER|NO\.?|#))?)`;
 const sn=String.raw`(?:(?:产\s*品|生\s*产|出\s*厂|整\s*机|设\s*备|机\s*身)?\s*序\s*列?\s*号|(?:出\s*厂|生\s*产|制\s*造|设\s*备|整\s*机)\s*编\s*号|SERIAL(?:\s*(?:NUMBER|NO\.?|#))?|S\s*[/／.\-]?\s*N\.?)`;
 const neg=String.raw`(?:CAT(?:ALOG(?:UE)?)?(?:\s*(?:NO\.?|#))?|P(?:ART)?\s*[/ ]?N(?:UMBER)?|REF(?:ERENCE)?|LOT(?:\s*(?:NO\.?|#))?|GMDN|FCC\s*ID|MAC|SERVICE(?:\s*(?:NO\.?|#))?|UDI|GTIN|DATE|REV(?:ISION)?|TYPE|INPUT|OUTPUT|POWER|FREQUENCY|VOLTAGE|RATING|VERSION|DESCRI(?:PTION|PCION)|MANUFACTUR(?:ER|ED)|产品名称|设备名称|规格参数|注册(?:证|号)|生产日期|生产批号|批号|物料号|部件号|组件号|电源|频率|额定电压|制造商)`;
 const sep=String.raw`(?=\s|[:#：=._]|$)`,start=new RegExp('^(?:('+md+')|('+sn+')|('+neg+'))'+sep,'i');
 const next=new RegExp('(?:[;,|]\\s*|\\s{1,})(?:'+md+'|'+sn+'|'+neg+')'+sep,'i');
 function parse(v){const x=norm(v),m=start.exec(x);if(!m)return null;const f=m[1]?'model':m[2]?'code':'other';const tail=x.slice(m[0].length).replace(/^[ \t:#=.;]+/,'');const lim=next.exec(tail);return{f,v:(lim?tail.slice(0,lim.index):tail).trim(),compound:!!lim,label:m[0]}}
 function admissible(x,f){x=norm(x);if(x.length<2||x.length>40||/[\u4e00-\u9fff]/.test(x)||!/^[A-Za-z0-9][A-Za-z0-9_.+\-/ ]*[A-Za-z0-9+)]$/.test(x))return false;
 if(/^(?:\d{4}[-/.]\d{1,2}(?:[-/.]\d{1,2})?|0?123|IP\s*X?\d[A-Z\d]?|[-0-9]+\s*(?:Hz|kV|VAC|VDC|V|mA|A|W|kW|VA|kVA|kg|mm)|\d+(?:\.\d+)?\s*[~/-]\s*\d+(?:\.\d+)?\s*(?:V|VAC|VDC|HZ|A|VA|W)|CE(?:\s*\d{4})?)$/i.test(x))return false;
 if((!/^(?:Number)\s+[0-9][A-Za-z0-9.\-/ ]*$/i.test(x)||f!=='model')&&/^(?:SN|S\/N|MD|REF|UDI|LOT|TYPE|SERIAL|NUMBER|NO|MODEL|CLASS|MFG|DATE|NONE|UNKNOWN|N\/A|MADE IN|SPECIFICATION)(?:[ .#:]|$)/i.test(x)||/XXX+|\?{2}|\*{2}|[0-9]____|yyyy|placeholder|example|sample|起止|示例/i.test(x))return false;
 if(/^(?:AC|DC)?\s*\d[\d .~/-]*(?:VAC|VDC|HZ|KHZ|MHZ|KV|KVA|KW|W|VA|V|MA|A)(?:[\s,/~.-]|$)/i.test(x))return false;
 if(f==='code')return /^[A-Z0-9][A-Z0-9._\-/]{2,30}$/i.test(x)&&/\d/.test(x);
 return /\d/.test(x)?x.split(' ').length<=4:(x.split(' ').length>=2&&x.split(' ').length<=4&&x.split(' ').some(w=>/^[A-Z]{2,8}$/.test(w)));
 }
 function box(q){const p=q?.poly;if(!Array.isArray(p)||p.length!==4||!p.every(z=>Array.isArray(z)&&z.length>=2&&z.slice(0,2).every(Number.isFinite)))return null;const xs=p.map(z=>z[0]),ys=p.map(z=>z[1]),l=Math.min(...xs),r=Math.max(...xs),t=Math.min(...ys),b=Math.max(...ys);if(!(r>l&&b>t))return null;return{l,r,t,b,x:(l+r)/2,y:(t+b)/2,h:b-t,w:r-l,score:Number(q.score)}}
 // Negative evidence only. A barcode data identifier never grants a model / serial claim.
 // A row printed twice in two languages can agree; unresolved duplicates must not be auto-selected.
 function review(raw){
  const result={};if(typeof raw!=='string'||!raw||raw.length>20000)return result;
  const lines=raw.split(/\r?\n/).map(norm).filter(Boolean);if(lines.length>350)return result;
  const values={model:new Set(),code:new Set()},unread={model:0,code:0},n={model:0,code:0};
  function strip(v){return norm(v).replace(/^\(\s*(?:1[Pp]|[Ss])\s*\)\s*/,'').replace(/^(M[O0]DE[LI1]|SERIAL)\s*[-–]\s*(NO\.?|NUMBER)(?=\s|[:.=]|$)/i,'$1 $2')}
  const full=v=>start.exec(strip(v));
  for(let i=0;i<lines.length;i++){
   const v=strip(lines[i]);let remaining=v,m=start.exec(v),count=0;
   while(m&&count++<8){
    let role=m[1]?'model':m[2]?'code':'other';
    let tail=remaining.slice(m[0].length).replace(/^[\s:#=.;]+/,''),nextMark=next.exec(tail);
    if(role!=='other'){
     ++n[role];let value=norm(nextMark?tail.slice(0,nextMark.index):tail);
     // The subsequent line is used only as a possible veto; it is never pushed into positive evidence.
     if(!value&&!nextMark&&i+1<lines.length&&!full(lines[i+1]))value=norm(lines[i+1]);
     if(value&&value.length<=80&&/[A-Za-z0-9]/.test(value)&&!/[?#*]{2,}/.test(value))values[role].add(fold(value));
     else ++unread[role];
    }
    if(!nextMark)break;remaining=tail.slice(nextMark.index).replace(/^[\s;,|]+/,'');m=start.exec(remaining);
   }
  }
  for(const f of fields)if(n[f]>1&&(values[f].size>1||unread[f]>0))result[f]='multiple-field-labels';
  return result
 }
 function evidence(raw,items){const lines=String(raw||'').split(/\r?\n/).map(norm).filter(Boolean);if(!lines.length||lines.length>350||raw.length>20000)return{};
 const marks=lines.map(parse),geo=Array.isArray(items)&&items.length===lines.length&&items.every((x,i)=>norm(x.text)===lines[i])?items.map(box):[];
 const bags={model:new Map(),code:new Map()},other=new Set(),ud=new Set();let claims={model:0,code:0},missing={model:0,code:0};
 function add(f,v,why){if(!admissible(v,f))return false;let w=bags[f].get(fold(v));if(!w){w={v:norm(v),reasons:[]};bags[f].set(fold(v),w)}w.reasons.push(why);return true}
 for(let i=0;i<lines.length;i++){const u=lines[i];for(const m of u.matchAll(/\(21\)\s*([A-Z0-9][A-Z0-9.\-/]{2,30})(?=\s*(?:\(|$))/ig))if(admissible(m[1],'code'))ud.add(fold(m[1]));const a=marks[i];if(a?.f==='other'&&a.v)other.add(fold(a.v));
 // OCR often merges an entire table row in one box (e.g. two different labeled columns).
 // Only split when the first label is itself recognized; never infer a field from a word in prose.
 if(a&&a.compound&&(!geo[i]||geo[i].score>=.83)){
  let tail=u.slice(start.exec(u)[0].length),round=0;
  while(round++<6){const at=next.exec(tail);if(!at)break;tail=tail.slice(at.index).replace(/^[\s;,|]+/,'');const m=start.exec(tail);if(!m)break;const sub=parse(tail);if(sub.f==='other'){if(sub.v)other.add(fold(sub.v))}else{claims[sub.f]++;if(!sub.v||!add(sub.f,sub.v,'typed-compound'))missing[sub.f]++}tail=tail.slice(m[0].length)}
 }}
 for(let i=0;i<lines.length;i++){const a=marks[i];if(!a||a.f==='other')continue;claims[a.f]++;const g=geo[i];
 if(a.v){if((!g||g.score>=0.83)&&add(a.f,a.v,'inline'))continue;missing[a.f]++;continue}
 if(!g||g.score<0.84){missing[a.f]++;continue}
 let right=[],below=[];
 for(let j=0;j<lines.length;j++){const q=geo[j];if(j===i||!q||q.score<.88||marks[j]||!admissible(lines[j],a.f))continue;const H=(g.h+q.h)/2,dy=Math.abs(q.y-g.y),d=q.l-g.r;
 if(q.h/g.h<.52||q.h/g.h>1.85)continue;
 if(dy<=.48*H&&d>=-.25*H&&d<=6.0*H){const blocked=geo.some((v,k)=>v&&k!==i&&k!==j&&Math.abs(v.y-g.y)<.56*H&&v.x>g.r&&v.x<q.l);if(!blocked)right.push(j)}
 if(q.y>g.y&&q.t-g.b>=-.2*H&&q.t-g.b<=.68*H&&Math.abs(q.l-g.l)<=.62*H){const blocked=geo.some((v,k)=>v&&k!==i&&k!==j&&v.y>g.y&&v.y<q.y&&Math.max(0,Math.min(q.r,v.r)-Math.max(q.l,v.l))>.3*Math.min(q.w,v.w));if(!blocked)below.push(j)}
 }let candidates=right.length?right:below;
 if(candidates.length===1&&add(a.f,lines[candidates[0]],right.length?'row':'column'))continue;missing[a.f]++
 }
 const out={};
 for(const f of fields){if(claims[f]>8||missing[f]||bags[f].size!==1)continue;const [k,v]=[...bags[f]][0];if(other.has(k)||bags[f==='model'?'code':'model'].has(k))continue;
 if(f==='code'&&(ud.size>1||(ud.size===1&&!ud.has(k))))continue;
 out[f]=v
 }
 // Already calibrated, well-populated column layouts remain valid without relying on OCR reading order.
 if(!out.model&&geo.length&&claims.model<=1&&bags.model.size===0&&lines.some(v=>/^(?:型\s*号?|号|规格型号|型号规格)\s*[:：]?$/.test(v))&&lines.filter(v=>/额定|电压|电流|功率|频率|容积|重量|耗电量/i.test(v)).length>=2&&typeof MPFieldEngine!=='undefined'){
  const q=MPFieldEngine.analyze({raw,boxes:items,current:{model:'',code:''}})?.model;
  if(q?.state==='suggest'&&['calibratedColumns','splitColumns'].includes(q.source)&&q.layoutAnchorCount>=3&&admissible(q.value,'model')&&!other.has(fold(q.value))&&lines.filter((s,i)=>fold(s)===fold(q.value)&&geo[i]?.score>=.91).length===1)out.model={v:q.value,reasons:['calibrated-column']};
 }
 const stop=review(raw);for(const key of fields)if(stop[key])delete out[key];
 return out}
 function init(t,r,raw){try{if(!t||t.bad||t.conflict||t.raw!==raw||r.mpCameraPending||r.mp53RetakeSupplement||r.v119RetakePrevious||!v53RepairAllowed(r)||/\n\s*---/.test(raw)||/\n\s*---/.test(String(r.raw||'')))return null;
 if(/(?:部件|组件|配件|适配器|电池|球管|兼容|适用|替换)(?:的)?\s*(?:型号|序列号)|(?:Component|Module|Accessory|Adapter|Battery|Compatible|Replacement|Tube)\s+(?:Model|Serial)|compatible\s+with|fits\s+models?/i.test(raw))return null;
 const e=evidence(raw,t.items);for(const f of fields)if(mp4Manual(r,f)||r.v121ClearFields?.includes(f))delete e[f];
 if(!Object.keys(e).length)return null;const p={t,r,raw,e,did:false,used:{}};ctx.set(r,p);return p}catch{return null}}
 function pick(p,k,old){if(!p?.e?.[k])return old;const v=p.e[k].v;if(!v)return old;
 // Avoid changing spelling, capitalization, or spacing of any already equivalent established value.
 if(fold(v)===fold(old))return old;
 p.did=true;p.used[k]=v;return v}
 function explicit(r,raw,old){const p=ctx.get(r);if(!p||p.raw!==raw||!p.used.code||p.t?.proof?.code||mp4Manual(r,'code'))return old;return p.used.code}
 function done(r){ctx.delete(r)}
 return{init,pick,explicit,done,review}
})();
