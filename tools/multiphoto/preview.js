const mpFoot=o.querySelector('.qr-foot');
const mpStrip=document.createElement('section');
mpStrip.className='mp-strip';
mpStrip.innerHTML='<div class="mp-tabs" aria-label="同一设备照片"></div><div class="mp-info" aria-live="polite"></div><div class="mp-options"></div>';
mpFoot.querySelector('.qr-actions').before(mpStrip);
const mpStyle=document.createElement('style');
mpStyle.textContent='#v155ImagePreview .qr-actions{grid-template-columns:repeat(4,minmax(0,1fr))!important}#v155ImagePreview .mp-strip{display:grid;gap:3px;pointer-events:auto}#v155ImagePreview .mp-tabs,#v155ImagePreview .mp-options{display:flex;flex-wrap:wrap;gap:4px}#v155ImagePreview .mp-strip button{color:#fff;background:#163c34e8;border:1px solid #83b9ad;border-radius:6px;min-height:28px;padding:1px 8px;font-size:12px;width:auto!important}#v155ImagePreview .mp-strip button[aria-pressed=true]{background:#008267}#v155ImagePreview .mp-info:not(:empty){background:#161a18e8;border-radius:5px;padding:3px 6px;color:white;font-size:12px;overflow-wrap:anywhere}#v155ImagePreview .mp-options:empty,#v155ImagePreview .mp-tabs:empty,#v155ImagePreview .mp-info:empty,#v155ImagePreview .mp-strip[hidden]{display:none!important}';
o.appendChild(mpStyle);
let mpPhotos=[],mpSelected=-1,mpDisplayUrl='',mpReadId=0,mpPicker=null,mpLoaded=false;
const mpTabs=mpStrip.querySelector('.mp-tabs'),mpInfo=mpStrip.querySelector('.mp-info'),mpOptions=mpStrip.querySelector('.mp-options');
const mpBtn=(host,label,onClick,pressed)=>{
  const b=document.createElement('button');
  b.type='button';b.textContent=label;b.disabled=busy;
  if(pressed!==undefined)b.setAttribute('aria-pressed',String(pressed));
  b.onclick=()=>Promise.resolve(onClick()).catch(e=>alert('补拍操作失败：'+(e.message||e)));
  host.append(b);
};
const mpShow=index=>{
  if(mpDisplayUrl)URL.revokeObjectURL(mpDisplayUrl);
  mpDisplayUrl='';
  mpSelected=index;
  if(index>=0&&mpPhotos[index]?.photo)mpDisplayUrl=URL.createObjectURL(mpPhotos[index].photo);
  img.src=mpDisplayUrl||u;
  o.querySelector('[data-v15333-share]').href=img.src;
  reset();
};
function mpPaint(){
  mpTabs.replaceChildren();mpOptions.replaceChildren();mpInfo.textContent='';
  button('supplement').disabled=busy||!mpLoaded||iA||photoQueueRunningV9||v112Waiting(h)||v112Running(h)||EI.has(h.id)||v195Syncing.has(h.id);
  if(mpSelected>=0){button('retake').disabled=true;button('retry').disabled=true;}
  if(!mpPhotos.length)return;
  mpBtn(mpTabs,'主图',()=>{mpShow(-1);paint()},mpSelected===-1);
  for(let i=0;i<mpPhotos.length;i++)mpBtn(mpTabs,'补拍 '+(i+1),()=>{mpShow(i);paint()},mpSelected===i);
  const p=mpPhotos[mpSelected];
  if(!p)return;
  const candidates=p.candidates||[];
  const current=String(h.code||'').trim();
  const note=p.status==='reading'?(busy?'正在用 Paddle 本地识别……':'上次补拍识别中断，可重新识别。')
    :p.status==='error'?'本地识别未完成。照片已保留，可重试或手工填写编号。'
    :!candidates.length?'没有读到明确的出厂编号，可以重试或手工填写。'
    :candidates.length===1&&current===candidates[0]?'已核对编号：'+current
    :current?'保留原编号 '+current+'。补拍候选：'+candidates.join('、')
    :'请核对补拍候选：'+candidates.join('、');
  mpInfo.textContent=note;
  const blocked=EI.has(h.id)||v195Syncing.has(h.id)||iA||photoQueueRunningV9||v112Waiting(h)||v112Running(h);
  if(blocked)return;
  for(const code of candidates.filter(x=>x!==current)){
    mpBtn(mpOptions,'使用 '+code,async()=>{
      if(busy)return;
      busy=true;
      try{await flush();
        const old=String(h.code||'').trim();
        if(old&&old!==code&&!confirm('将当前编号 '+old+' 替换为 '+code+'？'))return;
        await mpSaveSerial(h,code,true);
      }finally{busy=false;if(o.isConnected)paint();}
    });
  }
  mpBtn(mpOptions,'重识别补拍',()=>mpRun(mpSelected));
  mpBtn(mpOptions,'删除补拍',async()=>{
    if(busy||!confirm('只删除这张补拍照片，已填编号和主图不变。继续？'))return;
    busy=true;
    try{await flush();const updated=mpPhotos.filter((_,idx)=>idx!==mpSelected);await mpWrite(h.id,updated);mpPhotos=updated;mpShow(-1);}
    finally{busy=false;if(o.isConnected)paint();}
  });
}
async function mpLoad(){
  const req=++mpReadId,id=h.id;
  mpLoaded=false;mpPhotos=[];mpShow(-1);paint();
  try{
    const existing=await mpRead(id);
    if(o.isConnected&&req===mpReadId&&h.id===id){mpPhotos=existing;mpLoaded=true;paint();}
  }catch(e){UA('本机补拍照片读取失败，请关闭审核后重试。');}
}
async function mpRun(index,existingLock=false){
  if((busy&&!existingLock)||!mpPhotos[index]||iA||photoQueueRunningV9||v112Waiting(h)||v112Running(h)||EI.has(h.id)||v195Syncing.has(h.id))return;
  const rec=h,p=mpPhotos[index];
  busy=true;Bg(true);
  try{
    await flush();
    p.status='reading';await mpWrite(rec.id,mpPhotos);
    if(o.isConnected)paint();
    let raw='';
    try{raw=(await paddleAutoLocalV153(p.photo,'补拍铭牌（本地识别）',{allowSingle:true})).raw||'';}
    catch(e){p.status='error';await mpWrite(rec.id,mpPhotos);console.warn('supplement OCR failed',e);return;}
    const decision=decideSupplementSerial({raw,currentCode:rec.code,model:rec.model,manualCode:!!rec.mpSerialManual});
    p.candidates=decision.candidates;p.status='done';
    await mpWrite(rec.id,mpPhotos);
    if(decision.action==='fill'&&!String(rec.code||'').trim()&&!rec.mpSerialManual)await mpSaveSerial(rec,decision.code,false);
  }finally{Bg(false);if(!existingLock)busy=false;if(o.isConnected)paint();}
}
function mpPick(camera){
  if(busy||iA||!mpLoaded||v112Waiting(h)||v112Running(h)||EI.has(h.id)||v195Syncing.has(h.id))return;
  if(mpPhotos.length>=mpLimit){alert('每台设备最多两张补拍。可先删除一张补拍照片。');return;}
  menu.hidden=true;mpPicker?.remove();
  const input=document.createElement('input');mpPicker=input;
  input.type='file';input.accept='image/*';input.hidden=true;
  if(camera)input.setAttribute('capture','environment');
  o.append(input);
  const id=h.id;
  input.oncancel=()=>input.remove();
  input.onchange=async()=>{
    const file=input.files?.[0];input.remove();
    if(!file||!o.isConnected||h.id!==id||busy)return;
    busy=true;
    try{
      await flush();
      const crop=await cropInPreview(file);
      if(!crop||!o.isConnected||h.id!==id)return;
      const photo=await v146MakeEditPhoto(crop);
      if(!photo)throw new Error('图片无法读取');
      if(photo.size>8*1024*1024)throw new Error('照片过大，请裁剪到铭牌区域后重试');
      const next=[...mpPhotos,{photo,status:'saved',candidates:[]}];
      await mpWrite(id,next);
      mpPhotos=next;mpShow(next.length-1);
      await mpRun(mpSelected,true);
    }catch(e){alert('补拍失败：'+(e.message||e));}
    finally{busy=false;if(o.isConnected)paint();}
  };
  input.click();
}
