#!/usr/bin/env python3
"""Run after both new COS objects are uploaded, and before changing public Pages. Read only."""
import hashlib,gzip,urllib.request,json,re,sys
from pathlib import Path
r=json.loads(Path(sys.argv[1]).read_text());base='https://mingpai-ocr-1387910526.cos.ap-guangzhou.myqcloud.com/assets/'
H=lambda b:hashlib.sha256(b).hexdigest()
for o in r['cos']:
 url=base+o['name'];req=urllib.request.Request(url,headers={'Origin':'https://acly20-bot.github.io','Accept-Encoding':'gzip' if o['encoding'] else 'identity','Cache-Control':'no-cache'})
 with urllib.request.urlopen(req,timeout=90) as f:
  assert f.status==200 and f.geturl()==url;h=f.headers
  mime=h.get('Content-Type','').split(';')[0].strip().lower();assert mime in ('application/javascript','text/javascript'),(url,mime)
  assert (h.get('Content-Encoding','').lower().strip())==('gzip' if o['encoding']=='gzip' else ''),(url,h.get('Content-Encoding'))
  assert h.get('Access-Control-Allow-Origin') in ('*','https://acly20-bot.github.io')
  cc=h.get('Cache-Control','').lower().replace(' ','').split(',');age=[int(x.split('=')[1]) for x in cc if re.fullmatch(r'max-age=\d+',x)];assert 'public' in cc and 'immutable' in cc and len(age)==1 and age[0]>=86400
  disposition=h.get('Content-Disposition','').lower().strip()
  assert 'attachment' not in disposition or (disposition=='attachment' and h.get('x-cos-force-download','').lower().strip()=='true'),(url,disposition)
  b=f.read(o['wireBytes']+1);assert len(b)==o['wireBytes'] and H(b)==o['wireSHA'],(url,len(b),H(b))
 decoded=gzip.decompress(b) if o['encoding']=='gzip' else b
 assert len(decoded)==r['decodedBytes'] and H(decoded)==r['runtimeShaUnchanged']
 print('PASS immutable COS object GET, CORS/MIME/encoding, wire and decoded SHA/bytes',o['name'],flush=True)