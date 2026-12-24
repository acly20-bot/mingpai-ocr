// Explicit owner-confirmed nomenclature, separate from the general extraction policy.
function mpSpecificPlate2(lines,r){
 const mapping=[{maker:'广西威利方舟科技有限公司',model:'TCI-IV',generic:'注射泵',name:'双通道注射泵'}];
 const k=x=>String(x??'').normalize('NFKC').replace(/[‐‑‒–—−]/g,'-').replace(/\s*-\s*/g,'-').trim().toUpperCase();
 for(const m of mapping){
  if(r.manufacturer!==m.maker||!lines.some(x=>x===m.maker)||!(r.name===m.generic||r.name===m.name))continue;
  const models=lines.filter(x=>/^TCI\s*[-‐‑‒–—−]\s*[A-Za-z0-9]+(?:\s*[-‐‑‒–—−]\s*[A-Za-z0-9]+)?$/i.test(x)).map(k);
  if(!models.length||!models.every(x=>x===m.model)||!lines.some(x=>new RegExp('^'+m.generic+'(?:\\s*CE)?$','i').test(x)))continue;
  const mi=lines.indexOf(m.maker),ai=lines.findIndex(x=>k(x)===m.model),ni=lines.findIndex(x=>new RegExp('^'+m.generic+'(?:\\s*CE)?$','i').test(x));if(ai<0||ni<0||Math.abs(ai-ni)>2||Math.abs(mi-ai)>6)continue;const current=k(r.model);if(current!==m.model&&current&&lines.some(x=>k(x)===current))continue;
  return {model:m.model,name:m.name}
 }return null;
}