"""Step 4a. Deliberately messy version of each package, made by script. Each kind of mess is kept only if behaviour is unchanged:
all visible tests pass on the messy package, and each task's hidden tests pass on the messy package with the reference feature put back.
python messy.py FINAL.json OUT.json WORKERS      env SHARD=i/n"""
import sys, os, ast, re, json, random, collections, time; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from concurrent.futures import ProcessPoolExecutor, as_completed
from fixi_lib.mech import _Strip, _Locals
from fixi_lib import box as B
DEF = (ast.FunctionDef, ast.AsyncFunctionDef); MAXL = 1600
KEEP = set("_asdict _replace _fields _make _missing_ _ignore_ _value_ _name_ _fields_ _generate_next_value_ _member_map_ _value2member_map_ _order_ _abc_impl _field_defaults".split())
def private(s): return s.startswith("_") and s.strip("_") and not (s.startswith("__") and s.endswith("__"))
class NoAnn(ast.NodeTransformer):
    def _f(self, n):
        self.generic_visit(n)
        if not n.decorator_list:
            n.returns = None
            for a in n.args.posonlyargs + n.args.args + n.args.kwonlyargs + [x for x in (n.args.vararg, n.args.kwarg) if x]: a.annotation = None
        return n
    visit_FunctionDef = visit_AsyncFunctionDef = _f
def rename_private(T, frozen):
    """One meaningless name per private identifier, the same everywhere in the package."""
    d = set(); used = set(); strs = set(); stems = {x for p in T for x in p[:-3].split("/")}
    for t in T.values():
        for n in ast.walk(t):
            if isinstance(n, DEF + (ast.ClassDef,)): d.add(n.name)
            elif isinstance(n, ast.Attribute) and isinstance(n.ctx, ast.Store): d.add(n.attr)
            elif isinstance(n, ast.Name) and isinstance(n.ctx, ast.Store): d.add(n.id)
            elif isinstance(n, ast.Constant) and isinstance(n.value, str): strs.update(re.findall(r"\w+", n.value) if len(n.value) < 2000 else ())
    names = sorted(x for x in d if private(x) and x not in KEEP | strs | stems and x not in frozen); random.Random(len(names)).shuffle(names)
    mp = {x: ("__" if x.startswith("__") else "_") + f"q{i}" for i, x in enumerate(names)}; g = lambda x: mp.get(x, x)
    for t in T.values():
        for n in ast.walk(t):
            if isinstance(n, DEF + (ast.ClassDef,)): n.name = g(n.name)
            elif isinstance(n, ast.Attribute): n.attr = g(n.attr)
            elif isinstance(n, ast.Name): n.id = g(n.id)
            elif isinstance(n, ast.arg): n.arg = g(n.arg)
            elif isinstance(n, ast.keyword) and n.arg: n.arg = g(n.arg)
            elif isinstance(n, ast.ImportFrom):
                for a in n.names: a.name = g(a.name); a.asname = g(a.asname) if a.asname else None
            elif isinstance(n, ast.Import):
                for a in n.names: a.asname = g(a.asname) if a.asname else None
            elif isinstance(n, (ast.Global, ast.Nonlocal)): n.names = [g(x) for x in n.names]
            elif isinstance(n, ast.ExceptHandler) and n.name: n.name = g(n.name)
            elif isinstance(n, (ast.MatchAs, ast.MatchStar)) and n.name: n.name = g(n.name)
            elif isinstance(n, ast.MatchClass): n.kwd_attrs = [g(x) for x in n.kwd_attrs]
    return len(mp)
def modname(p, top): return (top.split("/")[-1] + "." + p[len(top)+1:-3].replace("/", ".")).removesuffix(".__init__")
def binds(body, p, top):
    """top-level names bound by these statements -> where the object comes from (None when it cannot be shared)"""
    o = {}; me = modname(p, top)
    for n in body:
        if isinstance(n, (ast.Import, ast.ImportFrom)):
            for a in n.names: o[(a.asname or a.name).split(".")[0]] = ("obj", absmod(n, p, top), a.name) if isinstance(n, ast.ImportFrom) else ("mod", a.name if a.asname else a.name.split(".")[0])
        elif isinstance(n, DEF + (ast.ClassDef,)): o[n.name] = ("obj", me, n.name)
        else:
            for x in ast.walk(n):
                if isinstance(x, ast.Name) and isinstance(x.ctx, ast.Store): o[x.id] = None
                elif isinstance(x, (ast.Import, ast.ImportFrom)):
                    for a in x.names: o[(a.asname or a.name).split(".")[0]] = None
                elif isinstance(x, DEF + (ast.ClassDef,)): o[x.name] = None
    return o
def movable(T, top):
    """Files that can be moved, with the names they bind, their __future__ flag and their length."""
    star = {n.module.split(".")[-1] for t in T.values() for n in ast.walk(t) if isinstance(n, ast.ImportFrom) and n.module and n.names[0].name == "*"}; M = {}
    for p, t in T.items():
        s = ast.unparse(t)
        if p.endswith(("__init__.py", "__main__.py")) or "__file__" in s or p.split("/")[-1][:-3] in star or any(isinstance(n, ast.ImportFrom) and n.names[0].name == "*" for n in t.body) or len(s) < 80: continue
        fut = any(isinstance(n, ast.ImportFrom) and n.module == "__future__" for n in t.body); M[p] = (binds([n for n in t.body if not (isinstance(n, ast.Assign) and ast.unparse(n.targets[0]) == "__all__")], p, top), fut, s.count("\n") + 1)
    return M
def fits(M, g, p):
    """Can file p join group g? Same future flags, size limit, and no name that means two different things."""
    if M[p][1] != M[g[0]][1] or sum(M[q][2] for q in g) + M[p][2] > MAXL: return False
    return all(M[q][0].get(k, v) == v and (k not in M[q][0] or v is not None) for q in g for k, v in M[p][0].items())
def merge(T, top, groups):
    out = dict(T); name = top.split("/")[-1]
    for gi, g in enumerate(groups):
        mods = {modname(p, top): p for p in g}; body = []; seen = set(); fut = False
        # files that others in the group import from come first
        dep = {p: {mods[m] for n in ast.walk(T[p]) if isinstance(n, ast.ImportFrom) for m in [absmod(n, p, top)] if m in mods} for p in g}; order = []
        while len(order) < len(g): r = [p for p in g if p not in order]; order.append(next((p for p in r if not (dep[p] - set(order) - {p})), r[0]))
        for p in order:
            for n in T[p].body:
                if isinstance(n, ast.ImportFrom) and n.module == "__future__": fut = True; continue
                if isinstance(n, ast.Assign) and ast.unparse(n.targets[0]) == "__all__": continue
                n = Abs(p, top).visit(ast.parse(ast.unparse(n)).body[0])
                if isinstance(n, ast.ImportFrom) and n.module in mods: n.names = [a for a in n.names if a.asname and a.asname != a.name]
                if isinstance(n, (ast.Import, ast.ImportFrom)):
                    if not n.names or ast.dump(n) in seen: continue
                    seen.add(ast.dump(n))
                body.append(n)
            out[p] = ast.parse(f"import sys\nimport {name}.m{gi:02d}\nsys.modules[__name__] = sys.modules['{name}.m{gi:02d}']")
        out[f"{top}/m{gi:02d}.py"] = ast.Module(([ast.parse("from __future__ import annotations").body[0]] if fut else []) + body, [])
    return out
def absmod(n, p, top):
    if not n.level: return n.module
    parts = (top.split("/")[-1] + p[len(top):-3].replace("/", ".")).split("."); base = parts[:len(parts) - n.level] if not p.endswith("__init__.py") else parts[:len(parts) - n.level]
    return ".".join(base + ([n.module] if n.module else []))
class Abs(ast.NodeTransformer):
    def __init__(s, p, top): s.p, s.top = p, top
    def visit_ImportFrom(s, n): n.module, n.level = absmod(n, s.p, s.top), 0; return n
def transform(src, top, kinds, frozen, groups=()):
    T = {p: ast.parse(s) for p, s in src.items()}
    if "docs" in kinds: T = {p: _Strip().visit(t) for p, t in T.items()}
    if "hints" in kinds: T = {p: NoAnn().visit(t) for p, t in T.items()}
    if "names" in kinds: rename_private(T, frozen)
    if "locals" in kinds: T = {p: _Locals().visit(t) for p, t in T.items()}
    T = {p: ast.parse(ast.unparse(ast.fix_missing_locations(t))) for p, t in T.items()}
    if groups: T = merge(T, top, groups)
    return {p: ast.unparse(ast.fix_missing_locations(t)) + "\n" for p, t in T.items()}
def run(c, files, targets):
    d = B.newdir()
    try: B.write(files, d); r = B.pytest(d, c["top"], targets, 110, dep=B.depdir(c))["rec"]; return {k for k, v in r.items() if v.get("o") == "passed"}
    finally: B.rmdir(d)
def make(c):
    t0 = time.time(); top = c["top"]; log = []; txt = " ".join([s for s in c["vis"].values()] + [s for f in c["feats"] for s in f["hidden"].values()] + [s for p, s in c["other"].items() if p.endswith(".py")]); frozen = set(re.findall(r"\b_\w+", txt)); V = set(c["visible_ids"])
    vt = [p for p in c["vis"] if not p.endswith(("conftest.py", "__init__.py"))]; fixed = {**c["other"], **c["vis"]}
    def vis_ok(kinds, groups=()):
        try: s = transform(c["src"], top, kinds, frozen, groups); miss = V - run(c, {**fixed, **s}, vt)
        except Exception as e: log.append(f"{kinds[-1]} {type(e).__name__} {str(e)[:80]}"); return None
        if miss: log.append(f"{kinds[-1]}{'/' + str(len(groups)) if groups else ''}: {len(miss)} tests changed"); return None
        return s
    kinds = []; best = None
    for k in ("docs", "locals", "names", "hints"):
        s = vis_ok(kinds + [k])
        if s: kinds.append(k); best = s
    G = []
    if best:
        BT = {p: ast.parse(s) for p, s in best.items()}; M = movable(BT, top); mods = sorted(modname(p, top) for p in best if not p.endswith("__main__.py")); d = B.newdir()
        def imports(groups):
            """Which modules import cleanly, each in a fresh order, when these groups are merged."""
            try: src = {p: ast.unparse(ast.fix_missing_locations(t)) + "\n" for p, t in merge(BT, top, groups).items()} if groups else best
            except Exception: return None
            w = B.newdir()
            try:
                B.write({**fixed, **src}, w); ok = set()
                for order in (mods, mods[::-1]):
                    rc, o = B.box(["/py/bin/python3", "-W", "ignore", "-c", "import importlib,sys\nfor m in sys.argv[1:]:\n    try: importlib.import_module(m); print('OKMOD', m)\n    except BaseException: pass", *order], w, os.path.dirname(top), 60, dep=B.depdir(c)); r = set(re.findall(r"^OKMOD (\S+)$", o, re.M)); ok = r if order is mods else ok & r
                return ok
            finally: B.rmdir(w)
        base = imports([]); R = random.Random(c["id"]); G = [[p] for p in sorted(M)]
        if not imports(G) or imports(G) < base: G = [g for g in G if (imports([g]) or set()) >= base]
        for p in R.sample([g[0] for g in G], len(G)):            # unrelated files end up together; every merge is import-checked
            src_g = next(g for g in G if p in g)
            if len(src_g) > 1: continue
            for g in R.sample([g for g in G if g is not src_g and fits(M, g, p)], k=min(5, sum(g is not src_g and fits(M, g, p) for g in G))):
                t = [x for x in G if x is not g and x is not src_g] + [g + [p]]
                if (imports(t) or set()) >= base: G = t; break
        if not vis_ok(kinds + ["files"], G):
            single = [[p] for g in G for p in g]; keepg = [g for g in G if vis_ok(kinds + ["files"], [g])] if len(G) <= 25 else []
            G = keepg if keepg and vis_ok(kinds + ["files"], keepg) else single if vis_ok(kinds + ["files"], single) else []
    def golds(kinds, G):
        bad = []
        for f in c["feats"]:
            try: s = transform({**c["src"], **f["gold"]}, top, kinds, frozen, G); p = run(c, {**fixed, **f["hidden"], **s}, sorted(f["hidden"])); ok = set(f["hidden_ids"]) <= p
            except Exception as e: ok = False; log.append("gold " + repr(e)[:80])
            if not ok: bad.append(f["name"])
        return bad
    bad = golds(kinds, G); tries = [(kinds, G)]
    if bad:
        for k2, g2 in [(kinds, [])] + [([x for x in kinds if x != z], G) for z in reversed(kinds)] + [(["docs", "locals"], [])]:
            b2 = golds(k2, g2) if vis_ok(k2 + ["x"], g2) else bad
            if len(b2) < len(bad): bad, kinds, G = b2, k2, g2
            if not bad: break
    s = transform(c["src"], top, kinds, frozen, G); c["versions"] = {"messy": s}; mv = sum(map(len, G)); c["messy"] = dict(kinds=kinds, merged=mv, groups=len(G), bad=bad, log=log)
    tot = lambda S: sum(len([l for l in x.splitlines() if l.strip()]) for x in S.values())
    return c, f"{c['project'][:22]:22s} kinds {','.join(kinds):24s} moved {mv:3d} of {len(c['src']):3d} files into {len(G):2d} | lines {tot(c['src'])} -> {tot(s)} | reference fails {bad} | {round(time.time()-t0)}s {log[:3]}"
if __name__ == "__main__":
    i, m = map(int, os.environ.get("SHARD", "0/1").split("/")); C = json.load(open(sys.argv[1]))[i::m]; R = []
    with ProcessPoolExecutor(int(sys.argv[3])) as ex:
        for q in as_completed([ex.submit(make, c) for c in C]):
            try: c, l = q.result(); R.append(c); print(l, flush=True)
            except Exception as e: print("ERR", repr(e)[:300], flush=True)
    json.dump(sorted(R, key=lambda c: c["id"]), open(sys.argv[2], "w")); print("MESSY", len(R), "packages")
