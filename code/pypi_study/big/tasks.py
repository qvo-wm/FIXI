"""Step 2a. Choose up to 8 independent features per package, remove them all, and check with real test runs that
 - the visible tests still pass without them, and
 - each feature's hidden tests fail without it and pass when only it is put back (3 runs).
python tasks.py VET.jsonl OUT.json WORKERS"""
import sys, os, json, collections, time, hashlib; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from concurrent.futures import ProcessPoolExecutor, as_completed
from fixi_lib import box as B
from big.cut import Pkg, Tests
MAXF, MINF, MINCHECK = 8, 4, 3
def passed(c, files, targets, seeds=(0,)):
    d = B.newdir()
    try:
        B.write(files, d); ok = None
        for s in seeds:
            r = B.pytest(d, c["top"], targets, 90, s, dep=B.depdir(c)); p = {k for k, v in r["rec"].items() if v.get("o") == "passed"}; ok = p if ok is None else ok & p
        return ok
    finally: B.rmdir(d)
def make(l):
    c = json.loads(l); c["files"] = {p: t if t.startswith("b64:") else t.replace("\r\n", "\n") for p, t in c["files"].items()}; why = collections.Counter()
    try:
        P, T = Pkg(c), Tests(c); enough = lambda G: sum(T.checks(k) * len(allp[k]) for k in G) >= MINCHECK; allp = collections.defaultdict(set)
        for t in c["pass"]: allp[T.key(t)].add(t)
        good = {k for k in allp if k in T.fn and k not in T.bad}; cand = []
        for f in P.features():
            K = {T.key(t) for t in f["tests"]}; G = K & good
            if not K: why["untested"] += 1; continue
            if any(k not in T.fn for k in K): why["unmappable"] += 1; continue
            if len(K) > .25 * len(allp): why["core"] += 1; continue
            if f["kind"] != "method":
                G = {k for k in G if not T.via_module(f["name"], [k])}
                if T.mentions(f["name"], {k for k in T.fn if k in K or k not in allp}): why["mentioned"] += 1; continue
            if not enough(G): why["few_tests"] += 1; continue
            f["K"], f["G"] = K, G; cand.append(f)
        # deterministic, spread over files, prefer features that need some code
        cand.sort(key=lambda f: (-min(f["size"], 60) // 15, hashlib.sha256((c["id"] + f["q"]).encode()).hexdigest())); pick = []; per = collections.Counter(); tot = 0
        def clean(S):  # tests left for each chosen feature after dropping tests that touch another chosen one
            return [f["G"] - set().union(*[g["K"] for g in S if g is not f] or [set()]) for f in S]
        for cap in (1, 2, 3):
            for f in cand:
                if len(pick) >= MAXF + 2 or f in pick or per[f["file"]] >= cap or tot + f["size"] > .25 * c["loc"]: continue
                if any(p1 == p2 and a1 <= b2 and a2 <= b1 for g in pick for p1, a1, b1 in g["spans"] for p2, a2, b2 in f["spans"]): continue
                if all(enough(g) for g in clean(pick + [f])): pick.append(f); per[f["file"]] += 1; tot += f["size"]
        if len(pick) < MINF: return c["project"], "few_features", len(cand), len(pick), dict(why), None
        other = {p: s for p, s in c["files"].items() if p not in P.src and p not in T.files}
        fin = None
        for attempt in range(3):
            names = {f["name"] for f in pick if f["kind"] != "method"}; K = set().union(*[f["K"] for f in pick])
            base = P.without(pick); vk = set(allp) & set(T.fn) - K; vis = T.keep(vk, names); cl = clean(pick)
            vt = [p for p in vis if not p.endswith(("conftest.py", "__init__.py"))]; V = passed(c, {**other, **vis, **base}, vt, (0, 1, 2))
            want = set().union(*[allp[k] for k in vk] or [set()]); out = []; drop = []
            if len(V) < 20 or len(V & want) < .8 * len(want): return c["project"], "visible_break", len(want), len(V), dict(why), None
            for f, G in zip(pick, cl):
                try:
                    lift = f["name"] if f["kind"] != "method" else None
                    hid = {p: s for p, s in T.keep(G, names - {f["name"]}, lift).items() if any(p == q for q, _ in G)}; ht = sorted(hid); ids = set().union(*[allp[k] for k in G])
                    ref = P.without([g for g in pick if g is not f], f)
                    miss = passed(c, {**other, **vis, **hid, **base}, ht); full = passed(c, {**other, **vis, **hid, **ref}, ht, (0, 1, 2)) & ids
                    vref = passed(c, {**other, **vis, **ref}, vt)
                    H = sorted(full - miss)
                    if not H or sum(T.checks(T.key(t)) for t in H) < MINCHECK or len(V - vref) > .02 * len(V): why["check_failed"] += 1; drop.append(f); continue
                    V_ = vref; out.append((f, hid, H, ref, V_))
                except Exception as e: why["cut_" + type(e).__name__] += 1; drop.append(f)
            if not drop and len(pick) <= MAXF: fin = out; break
            pick = [f for f in pick if f not in drop][:MAXF]
            if len(pick) < MINF: return c["project"], "few_valid", len(cand), len(pick), dict(why), None
        if not fin: return c["project"], "no_converge", len(cand), len(pick), dict(why), None
        V = set(V).intersection(*[x[4] for x in fin]); feats = []
        for f, hid, H, ref, _ in fin:
            code = "\n\n".join("\n".join(P.src[p].splitlines()[a-1:b]) for p, a, b in f["spans"])
            feats.append(dict(id=f"{c['id']}_{f['name']}", name=f["name"], cls=f["cls"], kind=f["kind"], file=f["file"], size=f["size"], helpers=[h[1] for h in f["helpers"]], code=code, hidden=hid, hidden_ids=H,
                              gold={p: s for p, s in ref.items() if s != base[p]}, leftover=sum(s.count(f["name"]) for s in base.values()) if len(f["name"]) > 5 else -1))
        r = {k: c[k] for k in ("id", "project", "rank", "version", "license", "uploaded", "url", "top", "name", "loc", "nfiles", "sec", "requires")}
        r.update(src=base, vis=vis, other=other, visible_ids=sorted(V), feats=feats); return c["project"], "ok", len(cand), len(feats), dict(why), r
    except Exception as e:
        import traceback; return c["project"], "err " + traceback.format_exc()[-400:], 0, 0, dict(why), None
if __name__ == "__main__":
    L = open(sys.argv[1]).read().splitlines(); t0 = time.time(); R = []; st = collections.Counter()
    with ProcessPoolExecutor(int(sys.argv[3])) as ex:
        for q in as_completed([ex.submit(make, l) for l in L]):
            p, s, a, b, w, r = q.result(); st[s.split()[0]] += 1; print(f"{p:32s} {s:14s} cand {a:3d} kept {b:2d} {w}", flush=True)
            if r: R.append(r)
    R.sort(key=lambda r: r["id"]); json.dump(R, open(sys.argv[2], "w"))
    print("TASKS", len(R), "packages", sum(len(r["feats"]) for r in R), "features", dict(st), round(time.time() - t0), "s")
