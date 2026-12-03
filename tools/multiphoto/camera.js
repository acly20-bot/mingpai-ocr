let mpCameraBusy=false;
// The main capture already exists in IndexedDB before this sheet is shown.
function mpCameraRear(id) {
  return new Promise(resolve=>{
    const o=document.createElement('div');
    o.id='mpCameraRearDialog';o.setAttribute('role','dialog');o.setAttribute('aria-modal','true');o.setAttribute('aria-label','补拍同一台设备');
    o.style.cssText='position:fixed;inset:0;z-index:100000;background:#0008;display:grid;place-items:center;padding:16px;box-sizing:border-box';
    o.innerHTML='<div style="max-width:380px;width:100%;padding:16px;background:white;border-radius:14px;color:#163c34;box-sizing:border-box"><h3 style="margin:0 0 8px">补拍同一台设备</h3><p style="margin:0 0 12px">主图已保存。拍下有出厂编号的背面铭牌，或只识别主图。</p><div style="display:grid;gap:8px"><button type="button" class="btn secondary" data-mp-camera="rear">拍背面</button><button type="button" class="btn light" data-action="cancel" data-mp-camera="skip">只识别主图</button></div><input hidden type="file" accept="image/*" capture="environment"></div>';
    const input=o.querySelector('input'), rear=o.querySelector('[data-mp-camera=rear]'),skip=o.querySelector('[data-mp-camera=skip]');
    let saving=false,done=false;
    const finish=added=>{if(done)return;done=true;o.remove();resolve(added);};
    rear.onclick=()=>input.click();
    skip.onclick=()=>{if(!saving)finish(false);};
    input.onchange=async()=>{
      const f=input.files?.[0];input.value='';
      if(!f||saving||done)return;
      saving=true;o.hidden=true;o.style.display='none';
      try{
        // Cancelling the rear crop returns to the rear/skip choice.
        const cropped=await UI(f);
        if(!cropped)return;
        const photo=await v146MakeEditPhoto(cropped);
        if(!photo||photo.size>8*1024*1024)throw new Error('照片不可用或过大，请裁剪后重试');
        await mpWrite(id,[{photo,status:'saved',candidates:[]}]);
        mpCameraReviewId=id;finish(true);
      }catch(e){alert('补拍未保存：'+(e?.message||e))}
      finally{saving=false;if(!done){o.hidden=false;o.style.display='grid';}}
    };
    o.addEventListener('keydown',e=>{if(e.key==='Escape'&&!saving){e.preventDefault();finish(false)}});
    document.body.appendChild(o);
  });
}
async function mpCameraAnalyze(rec) {
  const photos=await mpRead(rec.id);
  const p=photos.find(x=>x.status==='saved'||x.status==='reading');
  if(!p)return;
  p.status='reading';await mpWrite(rec.id,photos);
  UA('主图识别结束，正在用 Paddle 本地识别补拍的背面铭牌……');
  let raw='';
  try{raw=(await paddleAutoLocalV153(p.photo,'拍照流程补拍（本地识别）',{allowSingle:true})).raw||'';}
  catch(e){p.status='error';await mpWrite(rec.id,photos);console.warn('camera supplement OCR failed',e);return;}
  const latest=await v146GetRecord(rec.id);
  if(!latest)return;
  const d=decideSupplementSerial({raw,currentCode:latest.code,model:latest.model,manualCode:!!latest.mpSerialManual});
  p.candidates=d.candidates;p.status='done';await mpWrite(rec.id,photos);
  if(d.action==='fill'&&!String(latest.code||'').trim()&&!latest.mpSerialManual){
    await PA({...latest,code:d.code});rec.code=d.code;
  }
}
let mpCameraReviewId=null;
function mpOpenCameraReview(){
  const id=mpCameraReviewId;mpCameraReviewId=null;
  if(!id||document.visibilityState==='hidden'||document.getElementById('v155ImagePreview')||!c('cropModal').hidden||mpCameraBusy) return;
  const rec=v.find(r=>r.id===id);
  if(rec)v155OpenPreview(rec).catch(e=>console.warn('unable to open camera review',e));
}
async function mpMainCameraChange(e) {
  const file=e.target.files?.[0];e.target.value='';
  if(!file||mpCameraBusy)return;
  mpCameraBusy=true;
  try{
    const choice=await UI(file,{mode:'camera'});
    if(!choice?.file)return;
    if(choice.action==='capture-more'){
      await Gg([choice.file],[file],mpCameraRear);
    }else await Gg([choice.file],[file]);
  }finally{mpCameraBusy=false;}
}
