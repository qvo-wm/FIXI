"""merge.py PREFIX : join local shard files PREFIX.s*.json (list or dict) into PREFIX.json"""
import sys, glob, json
fs = sorted(glob.glob(sys.argv[1] + ".s*.json")); P = [json.load(open(f)) for f in fs]
m = {k: v for p in P for k, v in p.items()} if isinstance(P[0], dict) else [x for p in P for x in p]
assert len(m) == sum(map(len, P)), "duplicate keys across shards"; json.dump(m, open(sys.argv[1] + ".json", "w")); print(len(fs), "shards ->", len(m))
