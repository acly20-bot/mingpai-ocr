from pathlib import Path
import sys,json,hashlib,subprocess
# Usage (after COS verified) apply.py ROOT [expected_full_input_sha]. ROOT must be build staging, never source/live.
here=Path(__file__).resolve().parent; target=Path(sys.argv[1]).resolve(); d=here/'release/test-photoquality'; m=json.loads((here/'shell-receipt.json').read_text()); H=lambda b:hashlib.sha256(b).hexdigest()
formal={'index.html':'efbb65774def2d723aaeb6e067bd5d328a57c8e76ead49cdd85ea31548460852','core.html':'536196721e024775650cc02133061fefa3cbc75437130782565e18fced02163e','coi-serviceworker.js':'045865b6b7c9666a9d6ad6d1f169e674c72b60eab2c3b7977878bdbe0b25645b','version-v118-test.json':'af6e8970023c2a91f0a90cf881159468716644e80749e62388920e7f640497fb'}
scan=lambda:{p.relative_to(target).as_posix():H(p.read_bytes()) for p in target.rglob('*') if p.is_file()}
tree=lambda t:H(json.dumps(t,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode())
before=scan();assert (len(before) in (631,632) and len(sys.argv)==3 and tree(before)==sys.argv[2]) or ('--preview9' in sys.argv and len(before)==9)
assert all(before.get(k)==v for k,v in formal.items())
assert all(before.get('test-photoquality/'+k)==v for k,v in m['before'].items())
assert all(H((d/k).read_bytes())==v for k,v in m['after'].items())
for k in m['after']:(target/'test-photoquality'/k).write_bytes((d/k).read_bytes())
after=scan();changed={k:v for k,v in after.items() if before.get(k)!=v};assert set(before)==set(after) and changed=={'test-photoquality/'+k:v for k,v in m['after'].items()} and all(after[k]==v for k,v in formal.items())
print(json.dumps({'inputTree':tree(before),'outputTree':tree(after),'files':len(after),'unchanged':len(after)-4,'changed':changed},ensure_ascii=False))
