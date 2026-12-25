"""Generate A only. Feature off on every route except same-origin /test-photoquality/?mpcpu=a in actual WASM 1/2."""
from pathlib import Path
import hashlib,gzip,json,base64,io,zipfile
import sys
D=Path(sys.argv[2]); D.mkdir(parents=True,exist_ok=True)
B=Path(sys.argv[1])/'test-photoquality/experiment/field-evidence-v1234-test1-9193fe87233259e3.js'
s=B.read_bytes();target='9193fe87233259e3425cdf0bf60c6645782ac12d1fca31abfe76826425ddbdb3';sha=lambda b:hashlib.sha256(b).hexdigest()
assert sha(s)==target
add=r'''
function mpCpuStreamAEnabled(provider){
 if(provider!=="wasm"||typeof window==="undefined")return false;
 const n=mpOrtPoolV123?.started?Number(mpOrtPoolV123.ort.env.wasm.numThreads):0;
 if(n!==1&&n!==2)return false;
 try{const u=new URL(window.top.location.href);return u.origin===window.location.origin&&/(?:^|\/)test-photoquality(?:\/|$)/.test(u.pathname)&&u.searchParams.get("mpcpu")==="a"}catch{return false}
}
async function mpCpuStreamAPredict(ort,cv,config,crops,count,session){
 const startAt=performance.now();
 const shape=config.imageShape,h=shape[1],wmin=shape[2],settings={cv,config},dict=config.charDict;
 const descriptors=crops.map((m,inputIndex)=>{
   const ar=m.cols/Math.max(1,m.rows);
   const width=wg(Math.trunc(h*Math.max(wmin/Math.max(1,h),ar)),1,bi);
   return {inputIndex,width};
 }).sort((a,b)=>a.width-b.width||a.inputIndex-b.inputIndex);
 const result=[];
 for(let start=0;start<descriptors.length;start+=count){
   const group=descriptors.slice(start,start+count);
   const input=mi(ort,group.map(d=>Xi(settings,crops[d.inputIndex],d.inputIndex)),h);
   const decoded=pi(await XQ(session,input),dict);
   for(let i=0;i<decoded.length;i++)result.push({inputIndex:group[i].inputIndex,...decoded[i]});
 }
 result.sort((a,b)=>a.inputIndex-b.inputIndex);
 const out=result.map(({text,score})=>({text,score}));
 try{document.dispatchEvent(new CustomEvent("mp-cpu-a-measured",{detail:{threads:Number(mpOrtPoolV123.ort.env.wasm.numThreads),ms:performance.now()-startAt,rows:crops.length}}))}catch{}
 return out;
}
'''
x=b'async function ti({ort:a,';assert s.count(x)==1;s=s.replace(x,add.encode()+x)
x=b'if(!t?.session)throw new Error("Recognition model session is not initialized.");const n=WQ(c?.batchSize,K),EA=Zi';assert s.count(x)==1
s=s.replace(x,b'if(!t?.session)throw new Error("Recognition model session is not initialized.");if(mpCpuStreamAEnabled(t.provider))return mpCpuStreamAPredict(a,b,E,Z,WQ(c?.batchSize,K),t.session);const n=WQ(c?.batchSize,K),EA=Zi')
p=D/'release-a';p.mkdir(exist_ok=True);h=sha(s)
name=f'index-v1234-cpu-a-test1-{h[:12]}';compressed=gzip.compress(s,compresslevel=9,mtime=0);compressed=compressed[:9]+bytes([3])+compressed[10:]
assert sha(compressed)=='30bc47d2cc0f28b092840c2291926bb35e1cd0a69e461265fb882a1ba68612d4' and gzip.decompress(compressed)==s and b'mpCpuLabXi' not in s
for filename,data in ((name+'.js',compressed),(name+'-raw.js',s)):(p/filename).write_bytes(data)
meta={'baseline':target,'new_sha256':h,'sri':'sha256-'+base64.b64encode(bytes.fromhex(h)).decode(),'gzip':{'name':name+'.js','bytes':len(compressed),'sha256':sha(compressed),'Content-Type':'application/javascript; charset=utf-8','Content-Encoding':'gzip'},'raw':{'name':name+'-raw.js','bytes':len(s),'sha256':h,'Content-Type':'application/javascript; charset=utf-8','Content-Encoding':None},'cache':'public, max-age=31536000, immutable','prefix':'assets/','routes':{'base':'test-photoquality/','A':'test-photoquality/?mpcpu=a','other':'baseline'},'scope':'test-only; existing formal, test4.1 and COD/COS unchanged','b_removed':True,'rules':'98521f913a5dad02dbec28b392c0541105552f74f94fe992078b32b3ad2fc7da'}
(p/'manifest.json').write_text(json.dumps(meta,indent=2,ensure_ascii=False))
print(name,h,sha(compressed),len(s),len(compressed))
