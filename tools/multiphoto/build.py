"""Patch an immutable v1.19.1-test.4.2.4 bundle and only the test route."""
from pathlib import Path
import hashlib, json, re, subprocess, sys, tempfile

SRC=Path(__file__).resolve().parent
RUNTIME='index-B81hyAdU-v1191-date-test4.2.4-unified.js'
BUNDLE='index-v1200-multiphoto-test2.js'
SOURCE_DIGEST='53947a9c86727559028b3f2693655031b2a3dafdb2f5f53571f6edf859dc504b'

def change(s, old, new):
    assert s.count(old)==1,(old[:100],s.count(old))
    return s.replace(old,new,1)

def write_checked(path, value):
    path.write_text(value,encoding='utf-8')
    if path.suffix=='.html':
        scripts=re.findall(r'<script[^>]*>(.*?)</script>',value,re.S)
    else:
        scripts=[value]
    for i, js in enumerate(scripts):
        if js.strip():
            with tempfile.NamedTemporaryFile(suffix='.mjs',mode='w',encoding='utf-8') as f:
                f.write(js);f.flush()
                subprocess.run(['node','--check',f.name],check=True)

def patch_bundle(source):
    s=source.decode('utf-8')
    merge=(SRC/'merge.mjs').read_text().replace('export function ','function ')
    support=(SRC/'helpers.js').read_text()+(SRC/'camera.js').read_text()
    preview=(SRC/'preview.js').read_text()
    s=change(s,'async function v155OpenPreview(h)',merge+'\n'+support+'\nasync function v155OpenPreview(h)')
    s=change(s,'const nextPending=async()=>',preview+'\nconst nextPending=async()=>')
    s=change(s,'function WI(i){return new Promise((N,U)=>{const h=n.transaction(C,"readwrite");h.objectStore(C).delete(i),h.oncomplete=()=>N(),h.onerror=()=>U(h.error)})}',
      'function WI(i){return new Promise((N,U)=>{const h=n.transaction([C,k],"readwrite");h.objectStore(C).delete(i);h.objectStore(k).delete(mpKey(i));h.oncomplete=()=>N();h.onabort=h.onerror=()=>U(h.error||new Error("删除记录失败"))})}')
    s=change(s,'U[N.dataset.field]=N.dataset.field==="mandatoryVerification"?N.checked:N.value','N.dataset.field==="code"&&(U.mpSerialManual=true),U[N.dataset.field]=N.dataset.field==="mandatoryVerification"?N.checked:N.value')
    s=change(s,'<button type="button" data-v155-preview="cancel-menu">取消</button>',
      '<button type="button" data-v155-preview="supp-camera" hidden>拍照补拍</button><button type="button" data-v155-preview="supp-gallery" hidden>从相册补拍</button><button type="button" data-v155-preview="cancel-menu">取消</button>')
    s=change(s,'<button class="btn light" data-v155-preview="retry">重识别</button></div></div>',
      '<button class="btn light" data-v155-preview="retry">重识别</button><button class="btn light" data-v155-preview="supplement">补拍</button></div></div>')
    s=change(s,"(a!=='confirm'&&(EI.has(h.id)||v195Syncing.has(h.id)))};",
      "(a!=='confirm'&&(EI.has(h.id)||v195Syncing.has(h.id)));mpPaint()};")
    s=change(s,"v155PreviewState={record:h,photo,url:u};reset();paint();return true",
      "v155PreviewState={record:h,photo,url:u};await mpLoad();return true")
    s=change(s,"const showMenu=kind=>{for(const a of ['camera','gallery','paddle','space'])button(a).hidden=kind==='retake'?!['camera','gallery'].includes(a):!['paddle','space'].includes(a);menu.hidden=false};",
      "const showMenu=kind=>{const allowed={retake:['camera','gallery'],retry:['paddle','space'],supplement:['supp-camera','supp-gallery']}[kind]||[];for(const a of ['camera','gallery','paddle','space','supp-camera','supp-gallery'])button(a).hidden=!allowed.includes(a);menu.hidden=false};")
    s=change(s,"const afterQueue=()=>{if(o.isConnected)refreshReview().catch(console.warn)};",
      "const afterQueue=()=>{if(o.isConnected&&!busy)refreshReview().catch(console.warn)};")
    s=change(s,"o.qrDispose=()=>{stopKeyboard();window.removeEventListener('mingpai-qr-queue-finished',queueListener)};",
      "o.qrDispose=()=>{++mpReadId;if(mpDisplayUrl)URL.revokeObjectURL(mpDisplayUrl);mpPicker?.remove();stopKeyboard();window.removeEventListener('mingpai-qr-queue-finished',queueListener)};")
    s=change(s,"if(busy)return;if(a==='camera'||a==='gallery')","if(busy)return;if(a==='supp-camera'||a==='supp-gallery'){mpPick(a==='supp-camera');return}if(a==='camera'||a==='gallery')")
    s=change(s,"if(a==='retry'){showMenu('retry');return}","if(a==='supplement'){showMenu('supplement');return}if(mpSelected>=0&&(a==='retry'||a==='retake'))return;if(a==='retry'){showMenu('retry');return}")
    s=change(s,"document.body.appendChild(o);paint()}\nasync function v155ShowRetryChooser","document.body.appendChild(o);void mpLoad()}\nasync function v155ShowRetryChooser")
    s=change(s,'async function Gg(i,v146Originals=null)','async function Gg(i,v146Originals=null,mpRearStep=null)')
    s=change(s,'const M=N[h],d=LI();d.queueFailed','const M=N[h],d=LI();if(mpRearStep&&h===0)d.mpCameraPending=true;d.queueFailed')
    s=change(s,'return}UA(`批量照片已安全保存','return}if(mpRearStep)await mpRearStep(prepared[0].record.id);UA(`批量照片已安全保存')
    s=change(s,'try{await PA(N)}catch{}if(N.queueStatus==="done"',
      'try{await PA(N)}catch{}if(N.mpCameraPending&&!N.hardSelfHealPending){try{await mpCameraAnalyze(N);N.mpCameraPending=false;await PA(N)}catch(e){console.warn("camera supplement not completed",e)}}if(N.queueStatus==="done"')
    s=change(s,'window.dispatchEvent(new Event("mingpai-qr-queue-finished"))','window.dispatchEvent(new Event("mingpai-qr-queue-finished"));mpOpenCameraReview()')
    s=change(s,'c("cameraInput").addEventListener("change",async i=>{const N=i.target.files&&i.target.files[0];if(!N)return;const U=await UI(N);c("cameraInput").value="",U&&await Gg([U],[N])})',
      'c("cameraInput").addEventListener("change",i=>{mpMainCameraChange(i).catch(e=>alert("拍照失败："+(e?.message||e)))})')
    s=change(s,'c("cameraBtn").addEventListener("click",()=>c("cameraInput").click())','c("cameraBtn").addEventListener("click",()=>{if(!mpCameraBusy)c("cameraInput").click()})')
    s=change(s,'actions.innerHTML=custom==="preview"?',"""actions.innerHTML=custom==="camera"?'<button class="btn secondary" id="cropUseOriginal" data-crop-action="confirm">确认识别</button><button class="btn light" data-crop-action="capture-more">确认并补拍</button><button class="btn light" id="cropCancel" data-crop-action="close">取消</button>':custom==="preview"?""")
    return s

def package(source, out):
    assert hashlib.sha256(source).hexdigest()==SOURCE_DIGEST
    out.mkdir(parents=True,exist_ok=True)
    write_checked(out/BUNDLE,patch_bundle(source))
    print('PASS exact input digest; test2 runtime syntax correct')

def run(root, runtime):
    baseline={p.name:p.read_bytes() for p in root.iterdir() if p.is_file()}
    assert json.loads(baseline['version-v118-test.json'])['version']=='1.19.1'
    dest=root/'test-photoquality'
    manifest=dest/'version-v118-test.json'
    m=json.loads(manifest.read_text())
    assert m['mainJs']==RUNTIME and m['version']=='1.19.1-test.4.2.4'
    sha_file=SRC/'test2-runtime.sha256'
    if sha_file.exists():
        assert hashlib.sha256(runtime).hexdigest()==sha_file.read_text().strip(), 'COS upload does not match reviewed runtime'
    for name in ('index.html','core.html','coi-serviceworker.js'):
        p=dest/name
        s=p.read_text().replace(RUNTIME,BUNDLE).replace('1.19.1-test.4.2.4-date-r424-unified','1.20.0-test.2-multiphoto-cos-r2').replace('1.19.1-test.4.2.4','1.20.0-test.2').replace('mingpai-shell-v1191-test424-date-r424-unified','mingpai-shell-v1200-test2-multiphoto-cos-r2').replace('统一图片及键盘恢复测试版','拍照补拍测试版')
        write_checked(p,s)
    m.update(version='1.20.0-test.2',mainJs=BUNDLE,runtimeFiles=[BUNDLE],publishedAt='2026-12-03')
    manifest.write_text(json.dumps(m,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    assert baseline=={p.name:p.read_bytes() for p in root.iterdir() if p.is_file()}
    assert 'https://mingpai-ocr-1387910526.cos.ap-guangzhou.myqcloud.com/assets/'+BUNDLE in (dest/'core.html').read_text()
    print('PASS test2 points at COS; formal files unchanged')

if __name__=='__main__':
    if sys.argv[1]=='--package':package(Path(sys.argv[2]).read_bytes(),Path(sys.argv[3]))
    else:run(Path(sys.argv[1]),Path(sys.argv[2]).read_bytes())
