"""Drop near-duplicate codebases (token 5-gram Jaccard > 0.5), keeping pilot codebases first. python dedup.py OLD NEW OUT"""
import sys, json, re, hashlib
def sh(c):
    t = re.findall(r"\w+|[^\w\s]", re.sub(r"#.*", "", "\n".join(c["files"].values()))); return {hash(tuple(t[i:i+5])) for i in range(len(t) - 4)}
old = [json.loads(l) for l in open(sys.argv[1])]; new = [json.loads(l) for l in open(sys.argv[2])]
S = [(c, sh(c)) for c in old]; keep = []; drop = []
for c in new:
    s = sh(c); m = max(((len(s & t) / len(s | t), o["project"]) for o, t in S), default=(0, ""))
    if m[0] > .5: drop.append((c["project"], m[1], round(m[0], 2)))
    else: keep.append(c); S.append((c, s))
with open(sys.argv[3], "w") as f:
    for c in keep: f.write(json.dumps(c) + "\n")
print(len(old), "old,", len(new), "new, kept", len(keep), "dropped", drop[:12])
