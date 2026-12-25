#!/usr/bin/env python3
"""Read-only release gate: exact uploaded gzip/raw app and separate compact-rec tar bytes."""
import json,hashlib,gzip,re,urllib.request,sys
from pathlib import Path
m=json.loads(Path(sys.argv[1]).read_text())
assert m['model']['name']=='PP-OCRv6_small_rec_onnx_infer-lm1-65c2d218c5eb.tar'
assert m['model']['sha256']=='65c2d218c5eb4929d9c99ba8d3134b578cc7e24fd32c092f35476b8156366200'
assert m['model']['bytes']==21319680
H=lambda b:hashlib.sha256(b).hexdigest()
base='https://mingpai-ocr-1387910526.cos.ap-guangzhou.myqcloud.com/'
for kind,folder,mime in [('gzip','assets/',('text/javascript','application/javascript')),('raw','assets/',('text/javascript','application/javascript')),('model','models/',('application/octet-stream',))]:
 o=m[kind]; url=base+folder+o['name'];enc='gzip' if kind=='gzip' else ''
 with urllib.request.urlopen(urllib.request.Request(url,headers={'Origin':'https://acly20-bot.github.io','Accept-Encoding':enc or 'identity','Cache-Control':'no-cache'}),timeout=90) as r:
  assert r.status==200 and r.geturl()==url
  h=r.headers;assert h.get('Content-Type','').split(';')[0].strip().lower() in mime,(kind,h.get('Content-Type'))
  assert h.get('Content-Encoding','').strip().lower()==enc,(kind,h.get('Content-Encoding'))
  assert h.get('Access-Control-Allow-Origin') in ('*','https://acly20-bot.github.io'),(kind,h.get('Access-Control-Allow-Origin'))
  cc=h.get('Cache-Control','').lower().replace(' ','').split(',');ages=[int(x.split('=')[1]) for x in cc if re.fullmatch(r'max-age=\d+',x)]
  assert 'public' in cc and 'immutable' in cc and len(ages)==1 and ages[0]>=86400,(kind,cc)
  d=h.get('Content-Disposition','').lower().strip()
  assert 'attachment' not in d or (d=='attachment' and h.get('x-cos-force-download','').lower().strip()=='true'),(kind,d)
  b=r.read(o['bytes']+1)
  assert len(b)==o['bytes'] and H(b)==o['sha256'],(kind,len(b),H(b))
 if kind=='gzip':
  q=gzip.decompress(b);assert len(q)==m['raw']['bytes'] and H(q)==m['raw']['sha256']==m['new_sha256']
 print('PASS exact GET headers wire/bytes',folder+o['name'],flush=True)
