"""Remove public features from a package and split its tests into visible and hidden parts. Pure text/AST work; runs nothing."""
import ast, collections, re
DEF = (ast.FunctionDef, ast.AsyncFunctionDef)
def start(n): return min([n.lineno] + [d.lineno for d in getattr(n, "decorator_list", [])])
def private(s): return s.startswith("_") and not (s.startswith("__") and s.endswith("__"))

class Edit:
    """Collects line-range replacements for one file, then applies them bottom up."""
    def __init__(s, src): s.src, s.L, s.ops = src, src.splitlines(), []
    def put(s, a, b, new=()): s.ops.append((a, b, list(new)))
    def done(s):
        L = list(s.L); last = 10**9
        for a, b, new in sorted(s.ops, key=lambda o: -o[0]):
            if b >= last: raise ValueError("overlap")
            L[a-1:b] = new; last = a
        t = re.sub(r"\n{4,}", "\n\n\n", "\n".join(L)) + "\n"; ast.parse(t); return t

def bodies(t):
    for n in ast.walk(t):
        for f in ("body", "orelse", "finalbody"):
            b = getattr(n, f, None)
            if isinstance(b, list) and b and isinstance(b[0], ast.stmt): yield n, b

def strip(src, defs=(), names=(), allnames=(), keep_defs=None):
    """Delete definitions (by start line), import aliases called `names`, and `allnames` entries of __all__."""
    t = ast.parse(src); e = Edit(src); L = e.L; defs = set(defs); gone = set()
    for parent, b in bodies(t):
        dead = [n for n in b if isinstance(n, DEF + (ast.ClassDef,)) and n.lineno in defs]; rep = {}
        for n in b:
            if isinstance(n, (ast.Import, ast.ImportFrom)) and names:
                hit = [a for a in n.names if (a.asname or a.name) in names or (isinstance(n, ast.ImportFrom) and a.name in names)]
                if hit:
                    rest = [a for a in n.names if a not in hit]
                    if rest: n2 = type(n)(**{**{k: getattr(n, k) for k in n._fields}, "names": rest}); rep[n] = [" " * n.col_offset + ast.unparse(n2)]
                    else: dead.append(n)
        doc = len(b) and isinstance(b[0], ast.Expr) and isinstance(getattr(b[0], "value", None), ast.Constant)
        empty = not isinstance(parent, ast.Module) and all(n in dead for n in b)
        for k, n in enumerate(dead):
            if id(n) in gone: continue
            gone.add(id(n)); e.put(start(n), n.end_lineno, [" " * n.col_offset + "pass"] if empty and k == 0 else [])
        for n, new in rep.items(): e.put(n.lineno, n.end_lineno, new)
    if allnames:
        for n in t.body:
            if isinstance(n, (ast.Assign, ast.AugAssign, ast.AnnAssign)) and "__all__" in ast.dump(n.targets[0] if isinstance(n, ast.Assign) else n.target) and any(isinstance(x, ast.Constant) and x.value in allnames for x in ast.walk(n)):
                seg = "\n".join(L[n.lineno-1:n.end_lineno])
                for a in allnames: seg = re.sub(r"""[ \t]*(['"])%s\1[ \t]*,?[ \t]*(\n)?""" % re.escape(a), lambda m: "" if m.group(2) is None else ("" if seg[:m.start()].endswith("\n") else "\n"), seg)
                e.put(n.lineno, n.end_lineno, seg.split("\n"))
    # nested removals (a method inside a removed class) collapse into the outer one
    ops = sorted(e.ops, key=lambda o: (o[0], -o[1])); out = []
    for o in ops:
        if out and o[0] >= out[-1][0] and o[1] <= out[-1][1]: continue
        out.append(o)
    e.ops = out; return e.done()

def plain_uses(tree, name):
    """Lines that use a module-level name: bare, or as an attribute of something the file imported."""
    imp = {(a.asname or a.name).split(".")[0] for n in ast.walk(tree) if isinstance(n, (ast.Import, ast.ImportFrom)) for a in n.names}
    return [n.lineno for n in ast.walk(tree) if isinstance(n, ast.Name) and n.id == name or isinstance(n, ast.Attribute) and n.attr == name and _root(n) in imp]
def _root(n):
    while isinstance(n, ast.Attribute): n = n.value
    return n.id if isinstance(n, ast.Name) else None

def names_in(node):
    """identifier -> line numbers of uses (not definitions)"""
    d = collections.defaultdict(list)
    for n in ast.walk(node):
        if isinstance(n, ast.Name): d[n.id].append(n.lineno)
        elif isinstance(n, ast.Attribute): d[n.attr].append(n.end_lineno)
        elif isinstance(n, ast.Constant) and isinstance(n.value, str) and n.value.isidentifier(): d[n.value].append(n.lineno)
        elif isinstance(n, ast.keyword) and n.arg: pass
    return d

class Pkg:
    def __init__(s, c):
        s.c = c; s.top, s.name = c["top"], c["name"]; s.src = {p: c["files"][p] for p in c["src"]}; s.T = {p: ast.parse(t) for p, t in s.src.items()}
        s.uses = {p: names_in(t) for p, t in s.T.items()}; s.defs = []; s.dcount = collections.Counter()
        for p, t in s.T.items():
            for n in t.body:
                if isinstance(n, DEF + (ast.ClassDef,)): s.defs.append((p, n.name, None, n)); s.dcount[n.name] += 1
                if isinstance(n, ast.ClassDef):
                    for m in n.body:
                        if isinstance(m, DEF): s.defs.append((p, m.name, n.name, m)); s.dcount[m.name] += 1
            for n in ast.walk(t):
                if isinstance(n, DEF + (ast.ClassDef,)) and not any(n is d[3] for d in s.defs[-400:]): s.dcount[n.name] += 1
        s.tcount = collections.Counter(d[1] for d in s.defs if d[2] is None); s.allspan = {p: [(n.lineno, n.end_lineno) for n in t.body if isinstance(n, (ast.Assign, ast.AugAssign, ast.AnnAssign)) and "'__all__'" in ast.dump(n)] for p, t in s.T.items()}
        s.mods = {p.split("/")[-1][:-3] for p in s.src} | {p.split("/")[-2] for p in s.src if "/" in p}
    def outside(s, name, spans, ignore_all=True, plain=False):
        """Uses of name in package code outside the given (file, a, b) spans."""
        k = 0
        for p, u in s.uses.items():
            for l in (plain_uses(s.T[p], name) if plain and name in u else u.get(name, ())):
                if any(q == p and a <= l <= b for q, a, b in spans): continue
                if ignore_all and any(a <= l <= b for a, b in s.allspan[p]): continue
                k += 1
        return k
    def features(s):
        imp = {tuple(x.split("|")[:2]) for x in s.c["imp"]}; hit = collections.defaultdict(set)
        for tid, fs in s.c["pass"].items():
            for x in fs: p, q, _ = x.split("|"); hit[(p, q)].add(tid)
        out = []
        for p, name, cls, n in s.defs:
            if name.startswith("_") or (s.dcount[name] if cls else s.tcount[name]) > 1: continue
            if isinstance(n, ast.ClassDef):
                if n.decorator_list: continue
                kind, q = "class", name; T = set().union(*[v for (pp, qq), v in hit.items() if pp == p and qq.startswith(name + ".")] or [set()])
                if any(pp == p and qq.startswith(name + ".") for pp, qq in imp): continue
            else:
                q = f"{cls}.{name}" if cls else name; kind = "method" if cls else "function"; T = hit.get((p, q), set())
                if cls and cls.startswith("_") or (p, q) in imp or isinstance(n, ast.AsyncFunctionDef): continue
                if any(ast.unparse(d) not in ("staticmethod", "classmethod", "property", "lru_cache", "functools.lru_cache") for d in n.decorator_list): continue
            lines = n.end_lineno - n.lineno + 1; doc = ast.get_docstring(n, clean=False); body = lines - (len(doc.splitlines()) if doc else 0)
            if not (8 <= body <= (120 if kind == "class" else 80)) or (kind != "method" and name in s.mods): continue
            spans = [(p, start(n), n.end_lineno)]
            if s.outside(name, spans, plain=kind != "method"): continue
            help_ = []
            for _ in range(4):                       # private helpers used only by this feature go with it
                new = [(hp, hn, hc, h) for hp, hn, hc, h in s.defs if private(hn) and s.dcount[hn] == 1 and (hp, start(h), h.end_lineno) not in spans and not (hp == p and spans[0][1] <= h.lineno <= spans[0][2])
                       and any(a <= l <= b for q_, a, b in spans for l in s.uses[q_].get(hn, ())) and not s.outside(hn, spans + [(hp, start(h), h.end_lineno)], False)]
                if not new: break
                for hp, hn, hc, h in new: spans.append((hp, start(h), h.end_lineno)); help_.append((hp, hn, h.lineno))
            out.append(dict(file=p, name=name, cls=cls, kind=kind, q=q, line=n.lineno, body=body, helpers=help_, spans=spans, tests=sorted(T), size=sum(b - a + 1 for _, a, b in spans)))
        return out
    def without(s, feats, export=None):
        """Package source with these features removed; `export` is re-exported from the top-level package."""
        S = dict(s.src); D = collections.defaultdict(set)
        for f in feats:
            D[f["file"]].add(f["line"])
            for hp, hn, hl in f["helpers"]: D[hp].add(hl)
        N = {f["name"] for f in feats if f["kind"] != "method"} | {hn for f in feats for _, hn, _ in f["helpers"]}
        for p in S:
            t2 = strip(S[p], D.get(p, ()), N, N)
            if p in D:                               # imports that only the removed code needed
                a, b = names_in(s.T[p]), names_in(ast.parse(t2)); dead = {x for x in a if x not in b}
                if dead and not p.endswith("__init__.py"): t2 = strip(t2, (), {x for x in dead if x not in N}, ())
            if t2.split() != S[p].split(): S[p] = t2
        if export and export["kind"] != "method":
            i = s.top + "/__init__.py"; mod = s.name + "." + export["file"][len(s.top)+1:-3].replace("/", "."); mod = mod.removesuffix(".__init__")
            if mod != s.name and not re.search(r"import[^\n]*\b%s\b|^\s+%s,?\s*$" % (export["name"], export["name"]), S[i], re.M): S[i] = S[i].rstrip("\n") + f"\nfrom {mod} import {export['name']}\n"
        return S

class Tests:
    """Test files of a package, editable per test function."""
    def __init__(s, c):
        s.c = c; s.name = c["name"]; s.files = {p: c["files"][p] for p in c["tests"]}; s.fn = {}; s.bad = set(); s.T = {}
        for p, t in s.files.items():
            try: s.T[p] = T = ast.parse(t)
            except SyntaxError: continue
            filebad = False
            for n in T.body:
                if isinstance(n, ast.ImportFrom) and (n.level or (n.module or "").split(".")[0] == s.name) and (any(private(a.name) for a in n.names) or any(private(x) for x in (n.module or "").split("."))): filebad = True
                if isinstance(n, DEF) and n.name.startswith("test"): s.fn[(p, n.name)] = n
                if isinstance(n, ast.ClassDef):
                    for m in n.body:
                        if isinstance(m, DEF) and m.name.startswith("test"): s.fn[(p, n.name + "::" + m.name)] = m
            for k, n in s.fn.items():
                if k[0] == p and (filebad or s._priv(n)): s.bad.add(k)
    def _priv(s, n):
        for x in ast.walk(n):
            if isinstance(x, ast.Attribute) and private(x.attr) and not (isinstance(x.value, ast.Name) and x.value.id in ("self", "cls")): return True
            if isinstance(x, (ast.Name, ast.arg)) and (getattr(x, "id", None) or getattr(x, "arg", "")) in ("monkeypatch", "mocker", "patch", "mock"): return True
            if isinstance(x, ast.Attribute) and x.attr in ("patch", "__module__", "__file__"): return True
            if isinstance(x, (ast.Import, ast.ImportFrom)) and "._" in ast.unparse(x).replace(".__", ""): return True
        return False
    def checks(s, k):
        """Number of assertions in a test function."""
        return sum(isinstance(x, ast.Assert) or isinstance(x, ast.Call) and (getattr(x.func, "attr", "") or getattr(x.func, "id", "")).lower().startswith(("assert", "raises", "eq_")) for x in ast.walk(s.fn[k]))
    @staticmethod
    def key(tid): p, r = tid.split("::", 1); return p, r.split("[")[0]
    def keep(s, keys, dropnames, lift=None):
        """Test files containing only these test functions; imports of dropnames removed; feature `lift` imported from the top-level package."""
        out = {}; keys = set(keys); by = collections.defaultdict(set)
        for p, q in s.fn: by[p].add(q)
        for p, t in s.files.items():
            if p not in s.T: continue
            dead = [n.lineno for (pp, q), n in s.fn.items() if pp == p and (p, q) not in keys]
            if by[p] and len(dead) == len(by[p]): continue
            t2 = t
            if lift:
                for n in ast.walk(s.T[p]):
                    if isinstance(n, ast.ImportFrom) and any(a.name == lift and a.asname for a in n.names): raise ValueError("aliased")
            had = lift and any(isinstance(n, (ast.ImportFrom,)) and any(a.name == lift for a in n.names) for n in ast.walk(s.T[p]))
            t2 = strip(t, dead, set(dropnames) | ({lift} if had else set()), ())
            if had:
                T = ast.parse(t2); at = 0
                for n in T.body:
                    if isinstance(n, ast.ImportFrom) and n.module == "__future__" or (at == 0 and isinstance(n, ast.Expr) and isinstance(n.value, ast.Constant)): at = n.end_lineno
                    else: break
                L = t2.split("\n"); L.insert(at, f"from {s.name} import {lift}"); t2 = "\n".join(L)
            out[p] = t2
        return out
    def mentions(s, name, skip):
        """Uses of name outside the given test functions and outside imports (fixtures, tables, helpers)."""
        k = 0
        for p, T in s.T.items():
            sp = [(start(n), n.end_lineno) for q, n in s.fn.items() if q[0] == p and q in skip]
            k += sum(not any(a <= l <= b for a, b in sp) for l in plain_uses(T, name))
        return k
    def via_module(s, name, keys):
        """True if a test reaches the feature through a submodule object rather than a direct import or the package."""
        for k in keys:
            imp = {(a.asname or a.name).split(".")[0] for n in ast.walk(s.T[k[0]]) if isinstance(n, (ast.Import, ast.ImportFrom)) for a in n.names}
            for x in ast.walk(s.fn[k]):
                if isinstance(x, ast.Attribute) and x.attr == name and _root(x) in imp and not (isinstance(x.value, ast.Name) and x.value.id == s.name): return True
        return False
