"""Check the exact E3 uploader bytes. Raw JS, GitHub Pages CORS, no encoding."""
import hashlib, urllib.request, subprocess, tempfile
url='https://mingpai-ocr-1387910526.cos.ap-guangzhou.myqcloud.com/assets/lims-export-v1190-excel-e3-date-hidden.js'
origin='https://acly20-bot.github.io'
sha='7c026bc06a15c54040711e50d04ebd8c8816cff0df0ae442b0f9c93b7deb8ec0'
with urllib.request.urlopen(urllib.request.Request(url,headers={'Origin':origin,'Accept-Encoding':'identity','Cache-Control':'no-cache'}),timeout=90) as r:
    assert r.status==200 and r.geturl()==url
    h=r.headers
    assert h.get('Content-Type','').split(';')[0].strip().lower() in ('text/javascript','application/javascript')
    assert h.get('Content-Encoding','').strip().lower() in ('','identity')
    assert h.get('Access-Control-Allow-Origin') in (origin,'*')
    d=h.get('Content-Disposition','').lower().strip()
    assert 'attachment' not in d or (d=='attachment' and h.get('x-cos-force-download','').lower().strip()=='true')
    b=r.read(113932)
    assert len(b)==113931 and hashlib.sha256(b).hexdigest()==sha
with tempfile.NamedTemporaryFile(suffix='.js') as f:
    f.write(b);f.flush();subprocess.run(['node','--check',f.name],check=True)
print('PASS E3 exact COS module 113931 bytes, sha256 '+sha+'; GitHub Pages CORS and script MIME')

