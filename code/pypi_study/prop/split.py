"""Step 1. Fixed split by codebase, made once, before any rewrite or score exists. 60 test, 40 validation, rest training.
Codebases from the first pilot go to training only. python prop/split.py  (local; writes data/raw/prop/)"""
import json, random, os
D = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data/raw"); L = lambda f: json.load(open(f"{D}/{f}")); O = f"{D}/prop/split.json"
KEEP = ("id", "project", "version", "license", "uploaded", "loc", "files", "probe_scripts", "probes")
pilot = L("cb_P.json"); new = sorted(L("cb_F1.json") + L("cb_F2.json"), key=lambda c: c["id"]); assert not {c["id"] for c in pilot} & {c["id"] for c in new}
random.Random(20261217).shuffle(new); S = dict(test=new[:60], val=new[60:100], train=new[100:] + pilot); trial = random.Random(1).sample(sorted(S["train"], key=lambda c: c["id"]), 20)
assert len({c["project"] for v in S.values() for c in v}) == sum(map(len, S.values()))
if os.path.exists(O): assert json.load(open(O)) == {k: [c["id"] for c in v] for k, v in S.items()}, "split changed"
json.dump({k: [c["id"] for c in v] for k, v in S.items()}, open(O, "w"))
for k, v in [*S.items(), ("trial", trial)]: json.dump([{q: c[q] for q in KEEP} for c in v], open(f"{D}/prop/{k}.json", "w")); n = sorted(c["loc"] for c in v); print(k, len(v), "codebases; lines median", n[len(n) // 2], "range", n[0], n[-1])
