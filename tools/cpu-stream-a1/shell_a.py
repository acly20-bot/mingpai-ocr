from pathlib import Path
import hashlib,re,json,base64
import sys
D=Path(sys.argv[2]);P=D/'release-a';S=Path(sys.argv[1])/'test-photoquality'
meta=json.loads((P/'manifest.json').read_text()); old=json.loads((S/'version-v118-test.json').read_text()); dst=P/'test-photoquality';dst.mkdir(exist_ok=True)
oldh=old['runtimeSha256'];h=meta['new_sha256'];version='1.23.4-test.5-a1';v={**old,'version':version,'publishedAt':'2026-12-25','mainJs':meta['gzip']['name'],'runtimeFiles':[meta['gzip']['name']],'releaseRevision':'v1234-cpu-a1-r1-'+h[:12],'shellRevision':'v1234-cpu-a1-shell-r1-'+h[:12],'runtimeSha256':h,'transportSha256':meta['gzip']['sha256'],'transportBytes':meta['gzip']['bytes'],'fallbackMainJs':meta['raw']['name']}
def swap(s):
 for a,b in [(old['version'],version),(old['releaseRevision'],v['releaseRevision']),(old['shellRevision'],v['shellRevision']),(old['mainJs'],v['mainJs']),(old['fallbackMainJs'],v['fallbackMainJs']),(oldh,h),(old['transportSha256'],v['transportSha256']),(str(old['transportBytes']),str(v['transportBytes'])),('sha256-kZP+hyMyWeNCXN8L9gxmRXgqwS0fyjGr/naCZCXdvbM=',meta['sri'])]:s=s.replace(a,b)
 return s
(dst/'version-v118-test.json').write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n')
index=swap((S/'index.html').read_text());index=re.sub(r'const current=\{[^\n]+?\};',lambda _: 'const current='+json.dumps(v,ensure_ascii=False,separators=(',',':'))+';',index,count=1)
index=index.replace('字段证据辅助测试','低线程按批测试');(dst/'index.html').write_text(index)
core=swap((S/'core.html').read_text()).replace('上下页码跳转测试','低线程按批测试')
readout='''<script id="mp-cpu-a-status">
(() => { const start=()=>{ const p=document.querySelector('#advancedSettings');if(!p)return;
 let mode;try{const u=new URL(window.top.location.href);if(u.origin!==location.origin||!/(?:^|\\/)test-photoquality(?:\\/|$)/.test(u.pathname))return;mode=u.searchParams.get('mpcpu')==='a';}catch{return}
 const box=document.createElement('div');box.id='mpCpuAReadout';box.className='hint';box.setAttribute('aria-live','polite');p.appendChild(box);
 box.textContent=mode?'速度对照：已选择 A，尚无本页实测。请在本机 WASM 1/2 线程完成一张识别；云端、WebGPU 或 4 线程不启用 A。':'速度对照：原版。识别后的线程与总耗时可看「最近一次识别」。';
 document.addEventListener('mp-cpu-a-measured',ev=>{const d=ev.detail;if(!mode||!d||![1,2].includes(d.threads))return;box.textContent='速度对照：A 已实际运行 · WASM '+d.threads+' 线程 · '+d.rows+' 行 · 文字行识别 '+(d.ms/1000).toFixed(2)+' 秒（不含图像预处理、文字检测和填表）。';});
 };if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',start,{once:true});else start();})();</script>'''
assert core.count('</body>')==1;core=core.replace('</body>',readout+'</body>');(dst/'core.html').write_text(core)
sw=swap((S/'coi-serviceworker.js').read_text()).replace('const GZIP_DECODED_BYTES=11045595;',f"const GZIP_DECODED_BYTES={meta['raw']['bytes']};")
i=sw.index('  if(pinnedMain){\n    try{\n      const old=await');e=sw.index('  const options={mode:"cors"',i);sw=sw[:i]+sw[e:];core_bytes=(dst/'core.html').read_bytes()
sw,n1=re.subn(r'const BOUND_CORE_BYTES=\d+;',f'const BOUND_CORE_BYTES={len(core_bytes)};',sw,count=1)
sw,n2=re.subn(r'const BOUND_CORE_SHA(?:256)?="[a-f0-9]{64}";',lambda m:m.group(0).split('=')[0]+'="'+hashlib.sha256(core_bytes).hexdigest()+'";',sw,count=1)
assert n1==1 and n2==1,(n1,n2)
(dst/'coi-serviceworker.js').write_text(sw)
f=[x for x in dst.iterdir() if x.is_file()];assert len(f)==4
for x in f:assert old['mainJs'] not in x.read_text() and oldh not in x.read_text(),x
print([(x.name,hashlib.sha256(x.read_bytes()).hexdigest()[:10]) for x in f])
