"""Merge per-machine task files into the final set, and pick the trial tasks.  python merge.py OUT.json TRIAL.json IN.json..."""
import sys, os, json, random, collections
OLD = {f['id'] for c in (json.load(open(os.environ['EXCL'])) if os.environ.get('EXCL') else []) for f in c['feats']}   # tasks already used in an earlier trial
C = {}
for p in sys.argv[3:]:
    for c in json.load(open(p)):
        if len(c["feats"]) >= 2: C[c["id"]] = c
def toks(c): return set(" ".join(c["src"].values()).split())
L = sorted(C.values(), key=lambda c: c["id"]); T = {c["id"]: toks(c) for c in L}; keep = []
for c in L:                                          # near-duplicate packages (forks, generated families)
    d = next((k for k in keep if len(T[c["id"]] & T[k["id"]]) / min(len(T[c["id"]]), len(T[k["id"]])) > .6), None)
    if d: print("near-duplicate dropped:", c["project"], "~", d["project"])
    else: keep.append(c)
for c in keep: c["feats"] = sorted(c["feats"], key=lambda f: f["id"])
json.dump(keep, open(sys.argv[1], "w")); F = [(c, f) for c in keep for f in c["feats"]]
print("FINAL", len(keep), "packages", len(F), "tasks; kinds", dict(collections.Counter(f["kind"] for _, f in F)), "median lines", sorted(c["loc"] for c in keep)[len(keep)//2], "files", sorted(c["nfiles"] for c in keep)[len(keep)//2],
      "feature lines", sorted(f["size"] for _, f in F)[len(F)//2], "hidden tests", sorted(len(f["hidden_ids"]) for _, f in F)[len(F)//2], "solved by a quick solution", sum(bool(f["calib"][-1].get("solved")) for _, f in F))
print("per package", sorted(len(c["feats"]) for c in keep)); print(" ".join(c["project"] for c in keep))
pk = random.Random(int(sys.argv[2].split('_r')[-1].split('.')[0]) if '_r' in sys.argv[2] else 7).sample(keep, min(30, len(keep))); tr = []; ids = set()
for _ in range(9):
    for c in pk:
        r = [f for f in c["feats"] if f["id"] not in ids | OLD]
        if r and len(ids) < 30: ids.add(random.Random(sys.argv[2][-9:] + c["id"] + str(len(ids))).choice(r)["id"])
for c in keep:
    fs = [f for f in c["feats"] if f["id"] in ids]
    if fs: tr.append({**c, "feats": fs})
json.dump(tr, open(sys.argv[2], "w")); print("TRIAL", len(tr), "packages", sum(len(c["feats"]) for c in tr), "tasks")
