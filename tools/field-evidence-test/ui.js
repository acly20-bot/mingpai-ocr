/* Test-only, read-only model / serial evidence view. No record writes. */
(() => {
  'use strict';
  const scope = '[data-mp-field-open]', panelSel = '[data-mp-field-panel]';
  const list = document.getElementById('recordList');
  if (!list || !document.body) return;
  if (list.dataset.mpFieldInstalled) return;
  list.dataset.mpFieldInstalled = '1';
  const style = document.createElement('style');
  style.textContent = `
    .mp-field-entry{display:flex;justify-content:flex-end;align-items:center;min-width:0;margin:3px 0;pointer-events:none}
    button[data-mp-field-open]{font:inherit;font-size:12px!important;line-height:1.4!important;padding:4px 9px!important;max-width:100%;min-width:0!important;border:1px solid #87a9a3!important;border-radius:6px;background:#effaf5;color:#14554b;pointer-events:auto;touch-action:manipulation}
    [data-mp-field-panel]{box-sizing:border-box;max-width:100%;min-width:0;margin:3px 0;padding:7px 9px;border:1px solid #a5beb7;border-radius:7px;background:#f5fbf8;color:#19382f;font-size:12px;line-height:1.45;overflow-wrap:anywhere;pointer-events:auto}
    [data-mp-field-panel][hidden]{display:none!important}
    [data-mp-field-panel] strong{display:block;font-size:12px;margin:0 0 3px}
    [data-mp-field-panel] .mp-field-row{margin:3px 0;min-width:0;white-space:normal;overflow-wrap:anywhere}
    [data-mp-field-panel] [data-mp-field-state="review"]{color:#865215}
    [data-mp-field-panel] [data-mp-field-state="suggest"]{color:#005945}
    #v155ImagePreview button[data-mp-field-open]{width:auto!important;min-height:28px!important;background:rgba(255,255,255,.86)!important;color:#111!important;text-shadow:none!important}
    #v155ImagePreview [data-mp-field-panel]{max-height:min(25vh,180px);max-height:min(25dvh,180px);overflow:auto;overscroll-behavior:contain;touch-action:pan-y;background:rgba(248,253,250,.96);text-shadow:none}
  `;
  document.head.appendChild(style);
  let preview = null, previewObserver = null;
  const changedInputs = new WeakSet(), attachedOwners = new WeakSet();
  const labels = {model:'型号',code:'编号'};
  const states = {keep:'保留',suggest:'建议核对',review:'待核',manual:'人工核对'};
  const reasons = {'explicit-serial-udi-conflict':'序列号标签和 UDI（21）读数不同，请对照原图','weak-reverse-adjacency':'只有标签前一行出现候选，不能确定所属字段','repeated-model-unknown-row':'当前型号在原文中不止一次出现，但只识别出残缺的“型”，无法确认它们在同一行','aligned-partial-label-only':'本次文字框显示当前值与“型”按多行对齐，但标签不全、没有第二处独立文字印证，仍待核','layout-role-conflict':'分栏位置和明确的型号文字给出不同结果，请看原图','model-value-not-labelled-serial':'这串字符已有型号依据，未见它也是设备编号的独立证据','manual-lock':'已有手工输入，保留当前值','verified-existing-rule':'既有验证规则支持当前值','weak-unlabelled-candidate':'只有像编号/型号的候选字串，没有明确字段标签','no-field-evidence':'没有可确认的字段依据','competing-role-evidence':'存在多个互相冲突的候选','current-has-field-evidence':'当前值有相应字段依据','field-evidence':'对应标签或相关证据支持此候选','cross-field-ambiguity':'型号与编号候选存在冲突'};
  function sourceText(source,field){
    const label=field==='model'?'型号':'SN / 序列号';
    const descriptions={calibratedColumns:'完整型号标签与右列唯一值对齐，附近至少两种参数的标签和单位也对齐',splitColumns:'分开的“型”“号”两字紧邻同一行，右列值与其他参数行对齐',partialColumns:'“型”残缺；同一张图还有另一处完整相同字串，且至少三种参数行对齐，仅印证当前值',inline:label+'标签同一行',next:label+'标签后相邻行',prior:label+'标签前相邻行',parallel:'并列标签及对应值的位置顺序',udi:'UDI（21）序列号',geometry:'本次OCR文字框位置与文字证据一致',protected:'本次命中的既有规则',manual:'手工输入'};
    return [...new Set(String(source||'').split('+').map(k=>descriptions[k]).filter(Boolean))].join('；');
  }
  const clean = (s) => String(s ?? '').trim();
  const setText = (el, value) => {el.textContent = value;return el;};
  const element = (tag, value='') => setText(document.createElement(tag),value);
  const idForCard = card => card.querySelector('button[data-action="retry-choose"][data-id]')?.dataset.id || card.querySelector('[data-field="model"][data-id]')?.dataset.id || '';
  function close(owner){const p=owner.querySelector(panelSel),b=owner.querySelector(scope);if(p){p.hidden=true;p.replaceChildren();delete p.dataset.mpFieldRecord;}if(b)b.setAttribute('aria-expanded','false');}
  function addEntry(owner, before, mode){
    if(!owner || !before || owner.querySelector(scope))return;
    const row=element('div');row.className='mp-field-entry';
    const b=element('button','字段依据 / 通用对照');b.type='button';b.dataset.mpFieldOpen=mode;b.setAttribute('aria-expanded','false');row.appendChild(b);
    const panel=element('section');panel.dataset.mpFieldPanel=mode;panel.hidden=true;panel.setAttribute('aria-live','polite');
    before.before(panel,row);
    // No inherited data-action, so the original confirm/retry/delete dispatcher is unchanged.
    b.addEventListener('click', e=>{
      e.stopPropagation();
      if(!panel.hidden){close(owner);return;}
      panel.hidden=false;b.setAttribute('aria-expanded','true');panel.replaceChildren();
      const id=mode==='preview'?(owner.dataset.mpFieldRecord || undefined):idForCard(owner);
      const showMessage=msg=>panel.append(element('div',msg));
      try{
        if(!window.MPFieldCapture?.read||!window.MPFieldEngine?.analyze){showMessage('字段依据暂不可用，不影响原有识别。');return;}
        const original=window.MPFieldCapture.read(id);
        if(!original || (!clean(original.raw)&&!(original.boxes||[]).length&&!(original.barcode||[]).length)){
          showMessage('没有可供对照的识别原文，不影响现有记录。');return;
        }
        const recordId=clean(original.recordId||id||'');
        panel.dataset.mpFieldRecord=recordId;
        const capture={...original,current:{...(original.current||{})},locked:{...(original.locked||{})}};
        for(const f of ['model','code']){
          const input=owner.querySelector(mode==='preview'?`[data-qr-field="${f}"]`:`[data-field="${f}"]`);
          if(input){const value=String(input.value??'');if(value!==String(capture.current[f]??'')||changedInputs.has(input))capture.locked[f]=true;capture.current[f]=value;}
        }
        const started=performance.now(),answer=window.MPFieldEngine.analyze(capture);
        panel.dataset.mpFieldMs=(performance.now()-started).toFixed(3);
        panel.append(element('strong','字段依据（只供核对，不改变记录）'));
        for(const f of ['model','code']){
          let result=answer?.[f]||{state:'review',value:null,reason:'缺少可核对的证据'};
          const manuallyLocked=result.reason==='manual-lock'||capture.locked[f]===true||(Object.hasOwn(capture.locked,f)&&typeof capture.locked[f]==='string'&&capture.locked[f]===capture.current[f]);
          if(manuallyLocked)result={state:'manual',value:capture.current[f],reason:'manual-lock',source:'manual'};
          const state=Object.hasOwn(states,result.state)?result.state:'review';
          const line=element('div');line.className='mp-field-row';line.dataset['mpField'+(f==='model'?'Model':'Code')]='1';line.dataset.mpFieldState=state;line.dataset.mpFieldValue=String(result.value??'');line.dataset.mpFieldReason=String(result.reason??'');
          const current=clean(capture.current[f]),proposed=clean(result.value);
          const display=manuallyLocked||state==='keep'?`${labels[f]}：${current||'（未填）'} · ${manuallyLocked?'保留手工值':states[state]}`:state==='suggest'?`${labels[f]}：${current||'（未填）'} → ${proposed||'待核'} · ${states[state]}`:`${labels[f]}：${current||'（未填）'} · 待核${proposed&&proposed!==current?'（未确认候选：'+proposed+'）':''}`;
          line.append(element('div',display));
          const reason=manuallyLocked?'当前值为手工输入，未改动':(reasons[result.reason]||'暂不能确定依据，请人工核对');
          const evidence=sourceText(result.source,f);
          const detail=(result.reason==='field-evidence'||result.reason==='current-has-field-evidence'||result.reason==='verified-existing-rule')&&evidence?reason+'：'+evidence:reason;
          if(detail)line.append(element('div',detail));
          if(result.reason==='explicit-serial-udi-conflict'&&result.details){
            const parts=[['序列号标签',result.details.labelled],['UDI（21）',result.details.udi]];
            for(const [label,vs] of parts)if(Array.isArray(vs)&&vs.length)line.append(element('div',label+'：'+vs.slice(0,3).map(x=>String(x).slice(0,64)).join(' / ')));
          }
          panel.append(line);
        }
      }catch(_){panel.replaceChildren();showMessage('本次字段依据无法生成，可继续正常审核。');}
    });
    // A displayed comparison belongs to a particular record and set of input values.
    if(!attachedOwners.has(owner)){attachedOwners.add(owner);owner.addEventListener('input',e=>{const f=e.target?.dataset?.qrField||e.target?.dataset?.field;if(f==='model'||f==='code'){changedInputs.add(e.target);close(owner);}},true);}
  }
  const installCard = card => {if(card?.matches('article.card')&&idForCard(card)){const controls=card.querySelector('.controls');addEntry(card,controls,'card');}};
  const process = node => {
    if(node.nodeType!==1)return;
    if(node.matches('article.card'))installCard(node);
    else if(node.closest('article.card'))installCard(node.closest('article.card'));
    else for(const c of node.querySelectorAll('article.card'))installCard(c);
  };
  for(const c of list.querySelectorAll('article.card'))installCard(c);
  // Only inspect changed record cards; never iterate the entire document or run recognition on insertion.
  new MutationObserver(ms=>{for(const m of ms)for(const n of m.addedNodes)process(n);}).observe(list,{childList:true,subtree:true});
  function activatePreview(p){
    if(!p||p===preview)return;
    previewObserver?.disconnect();preview=p;
    const actions=p.querySelector('.qr-actions');if(!actions)return;addEntry(p,actions,'preview');
    // Preview reuses its DOM when swiping to another record or selecting a supplement.
    // Closing on those actual mutations also handles keyboard navigation and a new record with the same field values.
    previewObserver=new MutationObserver(ms=>{if(ms.some(m=>m.target===p||m.target===actions||m.target.matches?.('[data-v155-img]')))close(p);});
    previewObserver.observe(p,{attributes:true,attributeFilter:['data-object-url','data-mp-field-record']});
    previewObserver.observe(actions,{attributes:true,attributeFilter:['data-mp-photo']});
    const img=p.querySelector('[data-v155-img]');if(img)previewObserver.observe(img,{attributes:true,attributeFilter:['src']});
    // A navigation click can begin before the asynchronously loaded image changes.
    p.addEventListener('click',e=>{if(e.target.closest('[data-v155-preview="prev"],[data-v155-preview="next"],[data-v155-preview="close"], .mp-tabs'))close(p);},true);
  }
  const initial=document.getElementById('v155ImagePreview');if(initial)activatePreview(initial);
  new MutationObserver(ms=>{for(const m of ms){for(const n of m.removedNodes)if(n===preview){previewObserver?.disconnect();previewObserver=null;preview=null;}for(const n of m.addedNodes)if(n.nodeType===1&&n.id==='v155ImagePreview')activatePreview(n);}}).observe(document.body,{childList:true});
})();
