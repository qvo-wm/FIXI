import sys, json, statistics as S
C = {c["id"]: c for c in json.load(open(sys.argv[1]))}; F = {f["id"]: f for c in C.values() for f in c["feats"]}; A = []
for p in sys.argv[2:]:
    R = [json.loads(l) for l in open(p)]; conc = dict(zip("0123", map(int, __import__("os").environ.get("CONCS", "16,8,11,14").split(","))))[p[-7]]; ms = S.mean(r["sec"] for r in R); print(p[-9:], "mean s/run", round(ms), "steady runs/h", round(3600 * conc / ms)); A += R
first = []; before = []; files = []; same = 0
for r in A:
    h = F[r["task"]]["file"]; t = None; seen = []; turn = 0
    for m in r["msgs"]:
        if m["role"] == "assistant":
            turn += 1
            for c in m.get("tool_calls", []):
                try: a = json.loads(c["function"]["arguments"])
                except Exception: continue
                if c["function"]["name"] == "read_file":
                    q = str(a.get("path", "")).removeprefix("/w/").removeprefix("./")
                    if q == h and t is None: t = turn; before.append(len(set(seen)))
                    seen.append(q)
    first.append(t); files.append(len(set(seen)))
g = [t for t in first if t]; print("opened home file", len(g), "/", len(A), "| median turn", S.median(g), "| by turn 5:", sum(t <= 5 for t in g), "| median other files opened before it", S.median(before), "| median files opened", S.median(files))
for ok in (True, False): z = [f for f, r in zip(first, A) if r["ok"] == ok]; print("passed" if ok else "failed", len(z), "never opened it", sum(t is None for t in z), "median turn", S.median([t for t in z if t]), "median output tokens", S.median([r["ct"] for r in A if r["ok"] == ok]))
print("edited the home file", sum(F[r["task"]]["file"] in r["changed"] for r in A), "/", len(A))
