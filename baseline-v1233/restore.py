#!/usr/bin/env python3
"""Restore exactly the accepted v1.23.3 artifact. Independent from live service by default."""
from pathlib import Path
import argparse,base64,gzip,hashlib,json,re,runpy
F=Path(__file__).resolve().parent;K=('index.html','core.html','coi-serviceworker.js','version-v118-test.json');T='test-photoquality/';R='recognition-rules-v1184-r16.json'
H=lambda b:hashlib.sha256(b).hexdigest()
def need(v,msg):
 if not v:raise ValueError(msg)
def restore(out,rollback=False,cos=False):
 m=json.loads((F/'manifest.json').read_bytes());p=F.parent/'baseline-v1232'
 for n,h in m['parentBuilderPins'].items():need(H((p/n).read_bytes())==h,'Parent builder changed '+n)
 legacy=runpy.run_path(str(p/'restore.py'));parent=json.loads((p/'manifest.json').read_bytes());old=legacy['restore'](p.parent,parent,out,False)
 need(len(old)==626 and legacy['tree'](old)==m['parentTreeDigest'],'Frozen parent mismatched')
 previous={k:(out/k).read_bytes() for k in K}
 ov=(F/'overlay.json.gz.b64').read_bytes();need(H(ov)==m['overlaySha256'],'Overlay hash mismatch')
 payload=json.loads(gzip.decompress(base64.b64decode(b''.join(ov.split()),validate=True)));need(set(payload)==set(K)|{T+k for k in K},'Unexpected overlay members')
 for k,val in payload.items():
  b=base64.b64decode(val,validate=True);need(H(b)==m['pins'][k],'Bad artifact bytes for '+k);(out/k).write_bytes(b)
 final=legacy['scan'](out);need(set(old)==set(final) and len(final)==626 and {k for k in old if old[k]!=final[k]}==set(payload),'Wrong restore scope')
 need(legacy['tree'](final)==m['acceptedTreeDigest'] and all(final[k]==v for k,v in m['pins'].items()),'Frozen production differs from accepted Actions artifact')
 formal=m['formal']
 if rollback:
  for k,b in previous.items():(out/k).write_bytes(b)
  final=legacy['scan'](out);formal=m['rollbackFormal']
  need(legacy['tree'](final)==m['rollbackTreeDigest'] and all(final[k]==v for k,v in m['rollbackPins'].items()),'Rollback did not retain test.2 exactly')
 need(json.loads((out/'version-v118-test.json').read_bytes())==formal,'Formal version mismatch')
 need(json.loads((out/T/'version-v118-test.json').read_bytes())==m['test'],'Test manifest mismatch')
 legacy['bind_core'](out,formal,'')
 core=(out/'core.html').read_bytes();sw=(out/'coi-serviceworker.js').read_text()
 need('const BOUND_CORE_BYTES='+str(len(core))+';' in sw and 'const siblingScopes=["test-photoquality","quiz"]' in sw,'Formal core length/scope changed')
 # Deliberately retain the original signed-off test html and service-worker bytes, including their documented warm-reopen limitation.
 # No bypass of its service worker checks, no edits to the test scope, and no implied positive offline/warm test result.
 need(all(final[T+k]==m['pins'][T+k] for k in K),'Test original bytes changed')
 need(final[R]==final[T+R]==m['pins'][R] and final['quiz/index.html']==m['pins']['quiz/index.html'],'Rules / quiz mismatch')
 if cos:
  for plan in m['runtimePins']:legacy['verify_bundle'](plan,parent['cosPrefix'],parent['pagesOrigin'])
 print('PASS 626/626','rollback v1.23.2 + unchanged test.2' if rollback else 'v1.23.3 + unchanged test.2',legacy['tree'](final))
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--output',type=Path,required=True);a.add_argument('--rollback-formal-v1232',action='store_true');a.add_argument('--verify-live-runtimes',action='store_true');v=a.parse_args();restore(v.output,v.rollback_formal_v1232,v.verify_live_runtimes)

