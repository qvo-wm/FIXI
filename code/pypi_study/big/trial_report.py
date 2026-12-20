import sys, json, glob, collections
R = [json.loads(l) for p in sys.argv[2:] for l in open(p)]; C = {c["id"]: c for c in json.load(open(sys.argv[1]))}; T = collections.defaultdict(list)
for r in R: T[r["task"]].append(r)
n = len(R); print(n, "runs", len(T), "tasks | pass", round(sum(r["ok"] for r in R) / n, 3), "| tasks mixed", sum(0 < sum(r["ok"] for r in v) < len(v) for v in T.values()), "never", sum(not any(r["ok"] for r in v) for v in T.values()), "always", sum(all(r["ok"] for r in v) for v in T.values()))
m = lambda k: sorted(r[k] for r in R)[n // 2]; print("median turns", m("turns"), "output tokens", m("ct"), "mean", sum(r["ct"] for r in R) // n, "seconds", m("sec"), "| ends", dict(collections.Counter(r["end"] for r in R)), "| broke visible tests", sum(r["vis"][0] < r["vis"][1] for r in R), "| no edit", sum(not r["edits"] for r in R), "| nudged", sum(r["nudge"] > 0 for r in R))
print("per task:", " ".join(f"{sum(r['ok'] for r in v)}/{len(v)}" for v in T.values()))
F = {f["id"]: f for c in C.values() for f in c["feats"]}
for t, v in sorted(T.items(), key=lambda x: sum(r["ok"] for r in x[1])):
    f = F[t]; home = [any(x == f["file"] for x in r["read"]) for r in v]
    print(f"{C[v[0]['cb']]['project'][:20]:20s} {f['kind'][:6]:6s} {f['name'][:30]:30s} {sum(r['ok'] for r in v)}/{len(v)} hid {[r['hid'] for r in v]} quick {f['calib'][-1].get('solved')} opened home file {sum(home)} vis-broken {sum(r['vis'][0]<r['vis'][1] for r in v)} ends {[r['end'][:4] for r in v]}")
