#!/usr/bin/env python3
"""Apply only the verified opt-in WASM1/2 stream test entry after v1.23.4 formal promotion."""
from pathlib import Path
import sys,hashlib,json,subprocess
root=Path(sys.argv[1]);work=Path(sys.argv[2]);src=Path(__file__).resolve().parent
preview='--preview' in sys.argv
H=lambda b:hashlib.sha256(b).hexdigest()
def scan():return {p.relative_to(root).as_posix():H(p.read_bytes()) for p in root.rglob('*') if p.is_file()}
def tree(d):return H(json.dumps(d,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode())
formal={'index.html':'efbb65774def2d723aaeb6e067bd5d328a57c8e76ead49cdd85ea31548460852','core.html':'536196721e024775650cc02133061fefa3cbc75437130782565e18fced02163e','coi-serviceworker.js':'045865b6b7c9666a9d6ad6d1f169e674c72b60eab2c3b7977878bdbe0b25645b','version-v118-test.json':'af6e8970023c2a91f0a90cf881159468716644e80749e62388920e7f640497fb'}
old={'index.html':'bf783022fd2c84f38736cd20d21e3516d6cfd0ed74f2494c3effdafb0ebd81a8','core.html':'669003787ca11fddf9f92435ef9f190f278cae65629411fba5537c5d4d311500','coi-serviceworker.js':'16d4b6030c4f97abec7203f2b1c942dfbad070de90e7c2de62c6af41332edabb','version-v118-test.json':'13adee1c2e15f6ee8c085721b5b8a6955de30da024fa4ce0ab67479295ffe638'}
new={'index.html':'84824fe13e08e8569f5f722ee0d8f996bb2008783018c13c82e5496e7f345d42','core.html':'e40844c3875f44b5987d29bd2c99dcad14ea148a8775b676786db067336e7588','coi-serviceworker.js':'ab55b105a09e28956040d481775bce3f5abfc5553b763d8f576596582025fd56','version-v118-test.json':'0303cda200705deee9c526b523a3ffb419d8319ac95bc750f1d5dc6aad68c522'}
before=scan()
if not preview:assert len(before)==632 and tree(before)=='ac69fd55b1715eb323ddd8ae624492280659558e535fed3c00b9c6893a050348'
assert all(before[k]==v for k,v in formal.items())
assert all(before['test-photoquality/'+k]==v for k,v in old.items())
for prog in ('build_a.py','shell_a.py'):subprocess.run([sys.executable,'-I',str(src/prog),str(root),str(work)],check=True)
out=work/'release-a';test=out/'test-photoquality';meta=json.loads((out/'manifest.json').read_text())
assert meta['new_sha256']=='d7f7f7a25f5cc268b2ed64063d8da53d70e324c09dea98e8edfd5cee07709f60' and meta['gzip']['sha256']=='30bc47d2cc0f28b092840c2291926bb35e1cd0a69e461265fb882a1ba68612d4'
assert all(H((test/k).read_bytes())==v for k,v in new.items())
subprocess.run(['node','--check',str(test/'coi-serviceworker.js')],check=True)
subprocess.run(['node','--check',str(out/meta['raw']['name'])],check=True)
for k in new:(root/'test-photoquality'/k).write_bytes((test/k).read_bytes())
after=scan();changed={k:after[k] for k in after if before.get(k)!=after[k]}
assert set(before)==set(after) and changed=={'test-photoquality/'+k:v for k,v in new.items()} and all(after[k]==v for k,v in formal.items())
receipt={'inputTree':tree(before),'outputTree':tree(after),'files':len(after),'unchanged':len(after)-4,'changed':changed,'runtimeShaUnchanged':meta['new_sha256'],'decodedBytes':meta['raw']['bytes'],'cos':[{'name':meta[k]['name'],'encoding':'gzip' if k=='gzip' else None,'wireBytes':meta[k]['bytes'],'wireSHA':meta[k]['sha256']} for k in ('gzip','raw')]}
(work/'receipt.json').write_text(json.dumps(receipt,ensure_ascii=False,indent=2))
print(json.dumps(receipt,ensure_ascii=False))
