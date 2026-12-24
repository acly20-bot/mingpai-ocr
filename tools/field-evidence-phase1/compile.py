from hashlib import sha256
from pathlib import Path
import sys
D=Path(__file__).resolve().parent
src=Path(sys.argv[1]);dst=Path(sys.argv[2]);s=src.read_text();assert sha256(s.encode()).hexdigest()=='814a2c86e124e653b1adf8672dc1f35ddcc6ffd510d282640232be6ffd129472'
def rep(a,b):
 global s
 assert s.count(a)==1,(a,s.count(a));s=s.replace(a,b,1)
rep('const mpFC=(()=>{',(D/'semantics.js').read_text()+'\nconst mpFC=(()=>{')
rep('function dA(i){const N=String(i||"").replace','function dA(i,mpPhase=null){const N=String(i||"").replace')
rep('function zzPostClassify20261024(i,N,U,h,M,d,x){','function zzPostClassify20261024(i,N,U,h,M,d,x,mpPhase=null){')
rep('zzPostClassify20261024(N,U,h,QA,FA,YA,II);','zzPostClassify20261024(N,U,h,QA,FA,YA,II,mpPhase);')
rep('_A&&(_A[1]&&(gA=z(_A[1],"model").trim(),II(),YA.push("型号标签清理")))','_A&&(!mpPhase?.used.model)&&(_A[1]&&(gA=z(_A[1],"model").trim(),II(),YA.push("型号标签清理")))')
a='let QA=x?.value||"",FA=V?.value||"",YA=gA||r?.value||"",II=e?.value||"";';rep(a,'let QA=x?.value||"",FA=V?.value||"",YA=mpP1.pick(mpPhase,"model",gA||r?.value||""),II=mpP1.pick(mpPhase,"code",e?.value||"");')
rep('function cI(i,N,U){const h=String(N||"").trim();','function cI(i,N,U,mpPhase=null){const h=String(N||"").trim();')
rep('i.raw=h;const M=dA(h);i.name=M.name','i.raw=h;const M=dA(h,mpPhase);if(mpPhase?.did){const old=dA(h);M.name=old.name;M.manufacturer=old.manufacturer;if(!mpPhase.used.model)M.model=old.model;if(!mpPhase.used.code)M.code=old.code;const changed=["model","code"].filter(k=>mpPhase.used[k]&&old[k]!==M[k]);M.classifyNote=old.classifyNote+(changed.length?" + 通用字段证据："+changed.map(k=>k==="model"?"型号":"编号").join("、"):"")}i.name=M.name')
rep('cI(N,raw,engine);x8(N);','const mpPhase=previousSupplement?null:mpP1.init(mpFCT,N,raw);cI(N,raw,engine,mpPhase);x8(N);')
rep('const explicit=v10ExplicitCode(raw);if(explicit&&explicit!==r.code)','const explicit=mpP1.explicit(r,raw,v10ExplicitCode(raw));if(explicit&&explicit!==r.code)')
rep('const explicit2=v10ExplicitCode(raw);if(explicit2&&explicit2!==r.code)','const explicit2=mpP1.explicit(r,raw,v10ExplicitCode(raw));if(explicit2&&explicit2!==r.code)')
rep('v1201Reset(N);await PA(N,Object.keys(fix.proposed).length>0||(supplementCanRepair&&photos.length>0));','v1201Reset(N);await PA(N,!!mpPhase||Object.keys(fix.proposed).length>0||(supplementCanRepair&&photos.length>0));')
rep('finally{mpFC.end(mpFCT)}}','finally{mpP1.done(N);mpFC.end(mpFCT)}}')
# When a follow-up user correction comes in mid-run, the original merge transaction is authoritative.
# Record in-memory (only) the exact field change that survived all existing narrow rules, supplementary merge and actual save.
rep('const changed=["model","code"].filter(k=>mpPhase.used[k]&&old[k]!==M[k]);M.classifyNote=old.classifyNote+(changed.length?" + 通用字段证据："+changed.map(k=>k==="model"?"型号":"编号").join("、"):"")','const changed=["model","code"].filter(k=>mpPhase.used[k]&&old[k]!==M[k]);mpPhase.t.p1=Object.fromEntries(changed.map(k=>[k,{value:mpPhase.e[k].v,source:mpPhase.e[k].reasons[0]}]));M.classifyNote=old.classifyNote')
rep('protected:protectedValues,boxes:t.items||[],at:Date.now()','protected:protectedValues,p1:Object.fromEntries(keys.filter(k=>t.p1?.[k]?.value===current[k]&&!protectedValues[k]&&!mp4Manual(r,k)&&!photos?.length&&raw===t.raw).map(k=>[k,t.p1[k]])),boxes:t.items||[],at:Date.now()')
rep('return {recordId:actual,raw,current,locked,protected:protectedValues,boxes}','return {recordId:actual,raw,current,locked,protected:protectedValues,boxes,p1:(t?.raw===raw&&Date.now()-t.at<30*60*1000)?Object.fromEntries(keys.filter(k=>t.p1?.[k]?.value===current[k]&&!(k in locked)).map(k=>[k,t.p1[k]])): {}}')
rep("if(detail)line.append(element('div',detail));","if(detail)line.append(element('div',detail));const p1=original.p1?.[f];if(!manuallyLocked&&p1?.value===capture.current[f]){const how={inline:'明确的字段标签',row:'同一行的标签与数值',column:'同一列的标签与数值','typed-compound':'合并文字框内的字段边界','calibrated-column':'多组参数对齐的列'};line.append(element('div','本次识别按'+(how[p1.source]||'通用字段证据')+'取值；请对照照片。'))}")
# Compute negative evidence from the existing saved main text on every panel open, including after reopening.
# The engine's ordinary manual / supplementary / author-confirmed protections are not displaced.
rep('return {recordId:actual,raw,current,locked,protected:protectedValues,boxes,p1:', 'return {recordId:actual,raw,current,locked,protected:protectedValues,boxes,review:mpP1.review(mp53MainRaw(raw)),p1:')
rep("if(manuallyLocked)result={state:'manual'", "if(!manuallyLocked&&original.review?.[f]&&!Object.hasOwn(original.protected||{},f))result={state:'review',value:null,reason:'multiple-field-labels',source:''};if(manuallyLocked)result={state:'manual'")
rep("const reasons = {", "const reasons = {'multiple-field-labels':'同一张图中有多个型号或编号标签，读数不同或归属不清；保留原识别值，请按整机铭牌核对。',")
rep("if(!manuallyLocked&&p1?.value===capture.current[f])", "if(!manuallyLocked&&!original.review?.[f]&&p1?.value===capture.current[f])")
dst.write_text(s);print('upstream-built',len(s.encode()),sha256(s.encode()).hexdigest())
