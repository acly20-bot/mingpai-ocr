#!/usr/bin/env python3
"""Restore the byte-identical, public mingpai v1.23.2 Pages snapshot."""
import argparse
import base64
import gzip
import hashlib
import io
import json
import re
import subprocess
import tarfile
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE=Path(__file__).resolve().parent
N=('index.html','core.html','coi-serviceworker.js','version-v118-test.json')
TEST='test-photoquality/'
FILES=626
R16='recognition-rules-v1184-r16.json'

def need(ok,why):
    if not ok:
        raise ValueError(why)

def sha(raw):
    return hashlib.sha256(raw).hexdigest()

def scan(root):
    return {p.relative_to(root).as_posix():sha(p.read_bytes()) for p in root.rglob('*') if p.is_file()}

def tree(files):
    return sha(json.dumps(files,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode())

def baseline_bytes(root,meta,app):
    names=meta['oldBaseline']['parts']
    need(names==sorted(p.name for p in root.glob('part-*')) and len(names)==17,'Invalid original archive parts')
    raw=b''.join((root/name).read_bytes() for name in names)
    need(sha(raw)==meta['oldBaseline']['gzipSha256'],'v1.23.0 archive SHA mismatch')
    sums=(root/'BASELINE-SHA256SUMS').read_bytes()
    need(sha(sums)==meta['oldBaseline']['manifestSha256'],'Old manifest SHA mismatch')
    expected={}
    for line in sums.decode().splitlines():
        h,sep,path=line.partition('  ')
        need(sep and re.fullmatch('[0-9a-f]{64}',h) and path not in expected,'Invalid v1.23.0 manifest')
        expected[path.removeprefix('./')]=h
    need(len(expected)==FILES and tree(expected)==meta['oldBaseline']['treeDigest'],'Original manifest inventory mismatch')
    written=set()
    app.mkdir()
    with tarfile.open(fileobj=io.BytesIO(raw),mode='r:gz') as tar:
        for entry in tar:
            n=entry.name.removeprefix('./')
            p=Path(n)
            need(not p.is_absolute() and '..' not in p.parts and (entry.isdir() or entry.isfile()),'Unsafe original archive member')
            if not entry.isfile():
                continue
            need(n in expected and n not in written,'Unexpected archived file '+n)
            b=tar.extractfile(entry).read()
            need(sha(b)==expected[n],'Original archived file SHA mismatch: '+n)
            path=app/p
            path.parent.mkdir(exist_ok=True,parents=True)
            path.write_bytes(b)
            written.add(n)
    need(written==set(expected) and scan(app)==expected,'Incomplete original archive restoration')
    return expected

def apply_delta(app,delta,fingerprints,expected_dirty):
    before=scan(app)
    need(set(delta)==expected_dirty==set(fingerprints),'Unexpected delta paths')
    files={}
    for name,items in delta.items():
        orig=(app/name).read_bytes().splitlines(keepends=True)
        for slot in items:
            if isinstance(slot,list):
                need(len(slot)==2 and 0<=slot[0]<=slot[1]<=len(orig),'Invalid delta range')
        raw=b''.join(b''.join(orig[x[0]:x[1]]) if isinstance(x,list) else base64.b64decode(x,validate=True) for x in items)
        need(sha(raw)==fingerprints[name],'Unexpected delta bytes for '+name)
        files[name]=raw
    for name,raw in files.items():
        (app/name).write_bytes(raw)
    after=scan(app)
    need(set(before)==set(after) and {n for n in after if after[n]!=before[n]}==expected_dirty,'Unexpected content changed')
    return after

def bind_core(app,m,path):
    d=app/path
    core=(d/'core.html').read_bytes()
    outer=(d/'index.html').read_bytes()
    sw=(d/'coi-serviceworker.js').read_bytes()
    expected=f'const BOUND_CORE_SHA="{sha(core)}";'.encode()
    expected_sri=b'sha256-'+base64.b64encode(bytes.fromhex(m['runtimeSha256']))
    need(expected in sw and m['shellRevision'].encode() in sw and m['shellRevision'].encode() in core and m['shellRevision'].encode() in outer
        and m['mainJs'].encode() in core and expected_sri in core and expected_sri in sw,'Core/runtime binding mismatch: '+str(path))
    need(m['runtimeFiles']==[m['mainJs']] and m['rules']==R16 and sha((d/R16).read_bytes())==m['rulesSha256'],'Rule/runtime manifest mismatch: '+str(path))

def restore(root,meta,app,rollback=False):
    legacy=baseline_bytes(root,meta,app)
    wire=(HERE/'overlay.json.gz.b64').read_bytes()
    need(sha(wire)==meta['overlayFileSha256'],'Overlay SHA mismatch')
    patches=json.loads(gzip.decompress(base64.b64decode(b''.join(wire.split()),validate=True)))
    need(set(patches)=={'forward','rollback'},'Unexpected overlay form')
    need(len(legacy)==FILES and tree(legacy)==meta['oldBaseline']['treeDigest'],'Unexpected original tree')
    got=apply_delta(app,patches['forward'],meta['eightPins'],set(N)|{TEST+n for n in N})
    need(len(got)==FILES and tree(got)==meta['acceptedTreeDigest'],'Frozen v1.23.2/test.7 tree SHA mismatch')
    need(got[R16]==got[TEST+R16]==meta['r16Sha256'] and got['quiz/index.html']==meta['quizIndexSha256'],
         'Quiz or either r16 changed')
    good=meta['versions']['formal']
    if rollback:
        good=meta['versions']['rollbackFormal']
        got=apply_delta(app,patches['rollback'],meta['rollbackFormalPins'],set(N))
        need(len(got)==FILES and tree(got)==meta['rollbackTreeDigest'],'Rollback changed content outside formal root')
    selected={'formal':good,'test':meta['versions']['test']}
    for lane,d in [('formal',''),('test',TEST)]:
        manifest=json.loads((app/d/N[-1]).read_bytes())
        need(manifest==selected[lane],f'Unexpected release for {lane}')
        bind_core(app,manifest,d)
    print(f"PASS {FILES}/{FILES} [{good['version']} formal, {selected['test']['version']} test]; sha256={tree(got)}")
    return got

def fetch(url,origin,encoding,bytes_expected):
    req=urllib.request.Request(url,headers={'Origin':origin,'Accept-Encoding':'gzip' if encoding=='gzip' else 'identity',
                                         'User-Agent':'mingpai-baseline-gate/1.0'})
    with urllib.request.urlopen(req,timeout=45) as response:
        raw=response.read(bytes_expected+1)
        h=response.headers
        need(response.status==200 and response.geturl()==url,'Immutable COS URL did not return HTTP 200: '+url)
        need(h.get_content_type() in ('application/javascript','text/javascript'),'Wrong JavaScript MIME: '+url)
        need(h.get('Access-Control-Allow-Origin','').strip() in (origin,'*'),'Wrong Pages CORS: '+url)
        tags={re.sub(r'\s+','',x).lower() for x in h.get('Cache-Control','').split(',')}
        need({'public','immutable','max-age=31536000'}<=tags and not tags&{'no-store','no-cache','private'},'Unexpected immutable cache policy: '+url)
        actual=h.get('Content-Encoding','').strip().lower()
        need(actual in ('','identity') if encoding=='raw' else actual=='gzip','Unexpected encoding: '+url)
        disp=h.get('Content-Disposition','').strip().lower()
        force=h.get('X-Cos-Force-Download','').strip().lower()
        need((force=='true' and disp=='attachment') or (force in ('','false') and disp.split(';')[0] in ('','inline')),
            'Unexpected attachment metadata: '+url)
        need(len(raw)==bytes_expected and h.get('Content-Length',str(bytes_expected))==str(bytes_expected),
            'Unexpected transport byte length: '+url)
        return raw

def verify_bundle(item,base,origin):
    wire,raw_spec=(item[x] for x in ('gzip','raw'))
    for spec in (wire,raw_spec):
        need(re.fullmatch(r'index-[a-zA-Z0-9.-]+\.js',spec['file']),'Unexpected COS file name')
    a=fetch(base+wire['file'],origin,'gzip',wire['bytes'])
    b=fetch(base+raw_spec['file'],origin,'raw',raw_spec['bytes'])
    need(sha(a)==wire['sha256'] and sha(b)==raw_spec['sha256'] and gzip.decompress(a)==b,
         'COS SHA or decoded raw mismatch: '+wire['file'])
    subprocess.run(('node','--input-type=module','--check'),input=b,check=True)
    print('PASS COS runtime, headers, gzip/raw and Node syntax:',item['version'],wire['file'])

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--output',type=Path,required=True)
    ap.add_argument('--rollback-formal-v1231',action='store_true')
    ap.add_argument('--verify-live-runtimes',action='store_true')
    a=ap.parse_args()
    meta=json.loads((HERE/'manifest.json').read_bytes())
    restore(HERE.parent,meta,a.output,a.rollback_formal_v1231)
    if a.verify_live_runtimes:
        with ThreadPoolExecutor(max_workers=3) as pool:
            futures=[pool.submit(verify_bundle,item,meta['cosPrefix'],meta['pagesOrigin']) for item in meta['runtimePins']]
            for f in futures:f.result()
if __name__=='__main__':
    main()
