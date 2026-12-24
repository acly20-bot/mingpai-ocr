from pathlib import Path
import sys,hashlib
src=Path(sys.argv[1]);dest=Path(sys.argv[2]);S=Path(__file__).resolve().parent;s=src.read_text()
assert hashlib.sha256(src.read_bytes()).hexdigest()=='c217961b435a07d8c1d0f361fd2044c6020aa63e92bbd5c612a5550a2259c860'
def p(a,b):
 global s
 assert s.count(a)==1,(s.count(a),a[:80]);s=s.replace(a,b,1)
p('const mpP1=(()=>{',(S/'specific.js').read_text()+'\n'+(S/'fields.js').read_text()+'\nconst mpP1=(()=>{')
p('if(N.v119RetakePrevious){const prev=N.v119RetakePrevious;if(prev.key===v119Key(N.name))','const mpChanged2=await mpField2.apply(mpFCT,N,raw,manual,photos,previousSupplement||mpReadFailed||N.mpCameraPending);if(N.v119RetakePrevious){const prev=N.v119RetakePrevious;if(prev.key===v119Key(N.name))')
p('await PA(N,!!mpPhase||Object.keys(fix.proposed).length','await PA(N,mpChanged2||!!mpPhase||Object.keys(fix.proposed).length')
p('published.set(t.id,{raw,current,protected:protectedValues,p1:', 'published.set(t.id,{raw,current,protected:protectedValues,p2:t.p2||{},p2Review:t.p2Review||null,p1:')
p('return {recordId:actual,raw,current,locked,protected:protectedValues,boxes,review:', 'const fresh=t?.raw===raw&&Date.now()-t.at<30*60*1000;return {recordId:actual,raw,current,locked,protected:protectedValues,boxes,p2:fresh?t.p2||{}:{},p2Review:fresh?t.p2Review:null,review:')
p("if(manuallyLocked)result={state:'manual'", """const evidence2=original.p2?.[f];if(!manuallyLocked&&!Object.hasOwn(original.protected||{},f)){if(evidence2?.value===capture.current[f])result={state:'keep',value:evidence2.value,reason:evidence2.why,source:''};else if(f==='code'){const q=original.p2Review,gr=q?null:mpField2.ginfo(mp53MainRaw(original.raw));if(q||gr?.amb)result={state:'review',value:q?.value||gr.values[0],reason:'group-needs-barcode',source:''}}}if(manuallyLocked)result={state:'manual'""")
p('const reasons = {',"""const reasons = {'unit-serial-udi':'整机铭牌出厂编号与其 UDI（21）一致，不使用产品或部件编号。','name-vs-model':'跳过英文名称字段，型号紧邻型号和序列号栏。','exact-model-on-plate':'原图中有该型号，且与厂家、设备类型一致。','same-row-device-code':'编号标签和尾段在原图同一行相邻，按从左到右拼合。','local-barcode-confirmed':'已用原图局部条码确认，并保留印刷分组。','complete-grouped-serial':'重复的序列号标签均给出相同完整分组，原字段只有其中一段。','group-needs-barcode':'可见多段完整序列号，但 O、0 或其他字符不能仅凭文字确定；请按原图核对，旧短值并非整条。',""")
dest.write_text(s)