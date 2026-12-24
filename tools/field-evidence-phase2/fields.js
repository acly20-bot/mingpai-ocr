// Field arbitration for local pending main-plate data. Never fetch or invoke OCR.
const mpField2=(()=>{
 const norm=x=>String(x??'').normalize('NFKC').replace(/[‐‑‒–—−]/g,'-').replace(/[ \t]+/g,' ').trim();
 const key=x=>norm(x).replace(/\s*-\s*/g,'-').replace(/\s+/g,' ').toUpperCase();
 const uniq=a=>[...new Set(a)],one=a=>{const u=uniq(a);return u.length===1?u[0]:'';};
 const serialRx=/^(?:出厂(?:编号|序列号)|整机(?:编号|序列号)|机身(?:编号|序列号))\s*[:#=]\s*([A-Za-z0-9][A-Za-z0-9./-]{2,31})$/;
 const prodRx=/^(?:产品(?:编号|货号)|物料(?:号|编号)|货号)\s*[:#=]\s*([A-Za-z0-9][A-Za-z0-9./-]{2,31})$/;
 const comp=/\b(?:gantry|accessory|module|component|detector|tube|board|probe)\b|机架|探头|球管|组件|部件|附件/i;
 function unitCode(l,old){
  if(!l.some(x=>/^产品名称\s*[:=]/.test(x))||!l.some(x=>/^(?:产品|整机)型号\s*[:=]/.test(x)))return '';
  const sn=one(l.map(x=>x.match(serialRx)?.[1]).filter(Boolean));if(!sn||old===sn||(!l.some(x=>x.match(prodRx)?.[1]===old)&&old))return '';
  let agree=0,against=0;for(let i=0;i<l.length;i++){const m=l[i].match(/^\(21\)\s*([A-Za-z0-9./-]{3,32})[).,;]?\s*$/);if(!m)continue;
   let a=i-1;for(;a>=0&&i-a<13&&!/^\(01\)/.test(l[a]);a--);const bound=Math.max(0,a-2);
   const block=l.slice(bound,i+1).join(' ');if(comp.test(block))continue;if(m[1]===sn)agree++;else against++;
  }return agree&&!against?sn:'';
 }
 const mdLab=/^(?:(?:产品|设备|仪器)?型号(?:[、,/及 ]*规格)?|规格型号|MODEL(?: NO[.]?)?)\s*[:#=]?\s*$/i;
 const enName=/^(?:PRODUCT\s+NAME|NAME|DESCRIPTION)\s*[:=](?:.{2,75})$/i;
 const asset=/固定资产|资产(?:编码|标签|卡片|名称|编号)|使用部门|入账[日号]|校准(?:证书|日期|单位)|检测单位/;
 const serialLab=/^(?:序列号|出厂编号|SN\b|S\/N\b|SERIAL\b|IP(?:X?\d{1,2})\b)/i;
 function model(l,old){
  if(old&&!/^(?:name|product\s*name|description|型号|规格|CE(?:\s*0\d{3})?)\s*[:=]?$/i.test(old))return '';
  const vs=[];for(let i=0;i+3<l.length;i++)if(mdLab.test(l[i])&&enName.test(l[i+1])&&serialLab.test(l[i+3])){
   if(!l.slice(Math.max(i-7,0),i).some(x=>/^(?:产品名称|PRODUCT NAME)\s*[:=]/i.test(x))||l.slice(Math.max(0,i-2),i).some(x=>asset.test(x)))continue;const v=l[i+2];if(v.length<=28&&/^[A-Za-z][A-Za-z0-9./-]*(?: [A-Za-z0-9./-]+){0,2}$/.test(v)&&/\d/.test(v)&&!asset.test(v)&&!serialLab.test(v)&&!/\b(?:CE|AC|DC|HZ|NAME|MODEL)\b/i.test(v))vs.push(v)
  }return one(vs)
 }
 function maker(l,old){
  const m=old.match(/^(?:公司名称|生产企业名称|制造商名称)\s*[:=]\s*([\u3400-\u9fffA-Za-z0-9()（）· -]{3,65}(?:有限公司|有限责任公司|股份公司|仪器厂|设备厂))$/);
  if(!m||!l.includes(old)||/检测研究院|校准实验室|检测单位|医疗器械经营/.test(m[1]))return '';
  const other=uniq(l.map(x=>x.match(/^(?:生产企业名称|公司名称|制造商名称)\s*[:=]\s*(.{4,65})$/)?.[1]).filter(Boolean));return other.length===1?m[1]:''
 }
 function ginfo(raw){const l=normlines(raw);if(l.length<3||l.length>400)return null;
  const groups=[],g=/^[A-Z0-9]{3,7}(?: [A-Z0-9]{3,7}){2,5}$/i,lab=/^(?:[iIl1]{1,3}\s+)?SERIAL\s*(?:NUMBER|NO[.]?)\s*[:=]?\s*$/i;
  for(let i=0;i<l.length-1;i++)if(lab.test(l[i])&&g.test(l[i+1])&&/[A-Z]/i.test(l[i+1])&&/\d/.test(l[i+1]))groups.push(l[i+1].toUpperCase());
  if(groups.length<2)return null;
  const pattern=one(groups.map(x=>x.split(' ').map(q=>q.length).join('/')));if(!pattern)return null;
  const sig=x=>x.toUpperCase().replace(/[O0D]/g,'~');if(uniq(groups.map(sig)).length!==1)return {amb:true,values:uniq(groups),conflict:true};
  const candidate=groups[0],amb=uniq(groups).length>1||/[OD]/.test(candidate)&&/\d/.test(candidate);
  return {amb,values:uniq(groups),len:candidate.replace(/ /g,'').length,lengths:pattern.split('/').map(Number),sig:sig(candidate.replace(/ /g,''))}
 }
 const normlines=x=>String(x??'').split(/\r?\n/).map(norm).filter(Boolean);
 function geom(b){if(!b||!Array.isArray(b.poly)||b.poly.length!==4)return null;const p=b.poly,[a,d,c,z]=p;const w=Math.hypot(d[0]-a[0],d[1]-a[1]),h=Math.hypot(z[0]-a[0],z[1]-a[1]);return w>0&&h>0?{x:(d[0]+a[0]+z[0]+c[0])/4,y:(d[1]+a[1]+z[1]+c[1])/4,w,h,ux:(d[0]-a[0])/w,uy:(d[1]-a[1])/w,txt:norm(b.text),q:b.score,p}:null}
 function sameRight(a,b){const dx=b.x-a.x,dy=b.y-a.y,u=dx*a.ux+dy*a.uy,off=Math.abs(-dx*a.uy+dy*a.ux),gap=u-a.w/2-b.w/2;
  return a.q>=.78&&b.q>=.78&&Math.abs(a.uy)<.32&&Math.abs(a.uy-b.uy)<.18&&u>0&&gap>=-Math.min(a.h,b.h)*1.1&&gap<=Math.max(a.h,b.h)*2&&off<Math.max(a.h,b.h)*.79
 }
 function joinedCode(bs){
  const v=[];for(const a of bs){const m=a.txt.match(/^(?:设备编号|出厂编号|机身编号|编号)\s*[.:·#=]\s*([A-Za-z])$/);if(!m)continue;
   for(const b of bs){if(b===a||!sameRight(a,b))continue;
    const n=b.txt.replace(/\s*-\s*/g,'-');if(/^[\u3400-\u9fff][A-Z0-9]{1,5}(?:-[A-Z0-9]{1,12}){1,3}$/i.test(n)&&n.length<=30&&/\d{3,}/.test(n))v.push(m[1]+n)
   }
  }return one(v)
 }
 function checkedBarcodeShape(g,s){return typeof s==='string'&&g&&!g.conflict&&/^[A-Z0-9]+$/i.test(s)&&s.length===g.len&&s.toUpperCase().replace(/[O0D]/g,'~')===g.sig}
 function lightlySharpen(canvas,cx,radius,gain){
  const w=canvas.width,h=canvas.height,base=cx.getImageData(0,0,w,h),b=base.data;
  const temp=document.createElement('canvas');temp.width=w;temp.height=h;const tc=temp.getContext('2d',{alpha:false,willReadFrequently:true});if(!tc)return null;
  tc.filter='blur('+radius+'px)';tc.drawImage(canvas,0,0);const blur=tc.getImageData(0,0,w,h).data;
  const sharp=cx.createImageData(w,h);for(let i=0;i<b.length;i+=4){for(let c=0;c<3;c++){const d=b[i+c]-blur[i+c];sharp.data[i+c]=Math.abs(d)<2?b[i+c]:b[i+c]+gain*d}sharp.data[i+3]=255}
  cx.putImageData(sharp,0,0);temp.width=temp.height=1;return base
 }
 async function localBar(g,bs,blob){if(!g?.amb||g.conflict||!blob||!bs.length||typeof createImageBitmap!=='function')return '';
  const labs=bs.filter(a=>/^(?:[IL1]{1,3}\s+)?Serial\s*(?:Number|No[.]?)\s*[:=]?$/i.test(a.txt)&&Math.abs(a.uy)<.17&&a.q>.75).slice(0,4);
  if(!labs.length)return '';
  let bmp;const canvas=document.createElement('canvas'),found=new Set();
  try{bmp=await createImageBitmap(blob,{imageOrientation:'from-image'});const maxX=Math.max(...bs.map(a=>Math.max(...a.p.map(p=>p[0])))),maxY=Math.max(...bs.map(a=>Math.max(...a.p.map(p=>p[1]))));
   if(bmp.width<maxX-2||bmp.height<maxY-2||bmp.width<50||bmp.height<50||bmp.width*bmp.height>32000000)return '';
   for(const l of labs){const h=l.h,sx=Math.max(0,Math.floor(l.p[0][0]-h*2.75)),sy=Math.max(0,Math.floor(l.y-h*.05)),sw=Math.min(bmp.width-sx,Math.ceil(h*32.4)),sh=Math.min(bmp.height-sy,Math.ceil(h*3.75));
    if(sw<40||sh<8)continue;canvas.width=Math.min(900,sw);canvas.height=Math.max(12,Math.round(sh*canvas.width/sw));const cx=canvas.getContext('2d',{alpha:false,willReadFrequently:true});if(!cx)break;
    cx.drawImage(bmp,sx,sy,sw,sh,0,0,canvas.width,canvas.height);const read=()=>{try{const v=fieldGetBarcodeDecoder().readFieldCode128(canvas,cx);if(v){found.add(v);return true}}catch{}return false};
    if(!read()){const base=lightlySharpen(canvas,cx,1,1.8);if(base&&!read()){cx.putImageData(base,0,0);lightlySharpen(canvas,cx,1.6,1.1);read()}}
   }
  }catch{return ''}finally{bmp?.close();canvas.width=canvas.height=1}
  const str=one([...found]);if(!checkedBarcodeShape(g,str))return '';let off=0;return g.lengths.map(n=>{const a=str.slice(off,off+n);off+=n;return a}).join(' ')
 }
 function text(src,fields,boxes=[],context={}){
  const l=normlines(src);if(!l.length||l.length>400||/---\s*(?:补拍|OCR\.space\s*补充)/i.test(src))return {};
  const b=boxes.map(geom).filter(Boolean),u=unitCode(l,norm(fields.code)),v=model(l,norm(fields.model)),w=maker(l,norm(fields.manufacturer));let out={};
  if(u)out.code={value:u,why:'unit-serial-udi'};if(v)out.model={value:v,why:'name-vs-model'};if(w){const bare=String(fields.manufacturer??'').replace(/^(?:公司名称|生产企业名称|制造商名称)\s*[:：=]\s*/,'').trim();if(norm(bare)===w)out.manufacturer={value:bare,why:'company-prefix'}}
  const reg=mpSpecificPlate2(l,fields);if(reg){if(reg.model)out.model={value:reg.model,why:'exact-model-on-plate'};if(reg.name)out.name={value:reg.name,why:'confirmed-name-map'}}
  const z=joinedCode(b);if(z&&!out.code)out.code={value:z,why:'same-row-device-code'};
  return out
 }
 async function apply(t,r,S,preserved,photos,skip){
  if(!t||t.bad||t.conflict||t.raw!==String(S||'').trim()||/---\s*(?:补拍|OCR\.space\s*补充)/i.test(S)||skip||photos.length||r.v119RetakePrevious||!v53RepairAllowed(r))return false;
  const isProtected=k=>Object.prototype.hasOwnProperty.call(preserved,k)||mp4Manual(r,k)||(r.v121ClearFields||[]).includes(k)||(!!t.proof?.[k]?.value&&t.proof[k].value===String(r[k]??'').trim());
  const out=text(S,r,t.items||[]);if(out.name&&out.model&&isProtected('model')&&key(r.model)!==key(out.model.value))delete out.name;const group=ginfo(S);
  if(group&&!group.amb&&!group.conflict&&!isProtected('code')&&group.values.length===1&&String(r.code||'').length<group.len&&group.values[0].split(' ').includes(String(r.code||'').toUpperCase()))out.code={value:group.values[0],why:'complete-grouped-serial'};
  if(group&&!isProtected('code')&&group.amb&&!group.conflict){const read=await localBar(group,(t.items||[]).map(geom).filter(Boolean),t.blob);
   if(read)out.code={value:read,why:'local-barcode-confirmed'};else t.p2Review={field:'code',value:group.values[0],why:'group-needs-barcode'}
  }
  // Recheck manual/provenance after a conditional asynchronous bitmap decode.
  let changed=false;for(const [k,o]of Object.entries(out))if(!isProtected(k)&&norm(o.value)&&r[k]!==o.value){r[k]=o.value;(t.p2||(t.p2={}))[k]=o;changed=true}
  return changed
 }
 return {apply,text,ginfo}
})();