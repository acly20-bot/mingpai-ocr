"""Check the exact E1 uploader bytes. Raw JS, GitHub Pages CORS, no encoding."""
import hashlib, urllib.request, subprocess, tempfile
url='https://mingpai-ocr-1387910526.cos.ap-guangzhou.myqcloud.com/assets/lims-export-v1190-excel-e1.js'
origin='https://acly20-bot.github.io'
sha='b3a6abc8ea0d865e9dfa23ecdda37aeef57541f3d0cfea0691e04ceb3e27add8'
with urllib.request.urlopen(urllib.request.Request(url,headers={'Origin':origin,'Accept-Encoding':'identity','Cache-Control':'no-cache'}),timeout=90) as r:
    assert r.status==200 and r.geturl()==url
    h=r.headers
    assert h.get('Content-Type','').split(';')[0].strip().lower() in ('text/javascript','application/javascript')
    assert h.get('Content-Encoding','').strip().lower() in ('','identity')
    assert h.get('Access-Control-Allow-Origin') in (origin,'*')
    d=h.get('Content-Disposition','').lower().strip()
    assert 'attachment' not in d or (d=='attachment' and h.get('x-cos-force-download','').lower().strip()=='true')
    b=r.read(107206)
    assert len(b)==107205 and hashlib.sha256(b).hexdigest()==sha
with tempfile.NamedTemporaryFile(suffix='.js') as f:
    f.write(b);f.flush();subprocess.run(['node','--check',f.name],check=True)
print('PASS E1 exact COS module 107205 bytes, sha256 '+sha+'; GitHub Pages CORS and script MIME')
