"""Behaviour checks built on the sandbox."""
import ast, re
from .sandbox import run
from .edits import FENCE

def code_of(text):
    b = [m.group(1) for m in FENCE.finditer(text)]
    return max(b, key=len) if b else None

def private_use(node):
    for n in ast.walk(node):
        nm = n.attr if isinstance(n, ast.Attribute) else n.id if isinstance(n, ast.Name) else None
        if nm and nm.startswith("_") and not (nm.startswith("__") and nm.endswith("__")) and nm != "_": return True
        if isinstance(n, ast.ImportFrom) and any(a.name.startswith("_") for a in n.names): return True
    return False

def split_functions(script, prefix, rename=None):
    """Keep preamble plus valid functions with the prefix; drop any that touch private names."""
    try: t = ast.parse(script)
    except (SyntaxError, ValueError): return None, []
    pre, fns = [], []
    for n in t.body:
        if isinstance(n, ast.FunctionDef) and n.name.startswith(prefix):
            if not private_use(n): fns.append(n)
        elif isinstance(n, (ast.Import, ast.ImportFrom, ast.FunctionDef, ast.ClassDef, ast.Assign)):
            if private_use(n): return None, []
            pre.append(n)
    for i, f in enumerate(fns):
        if rename: f.name = f"{rename}{i+1}"
    return "\n".join(ast.unparse(n) for n in pre), [ast.unparse(f) for f in fns]

def exec_lines(files):
    """Lines inside function bodies that hold executable statements (docstrings excluded)."""
    s = set()
    for p, src in files.items():
        for f in ast.walk(ast.parse(src)):
            if isinstance(f, ast.FunctionDef):
                for b in f.body:
                    for n in ast.walk(b):
                        if isinstance(n, ast.stmt) and not (isinstance(n, ast.Expr) and isinstance(n.value, ast.Constant)) and not isinstance(n, (ast.FunctionDef, ast.ClassDef, ast.Global, ast.Nonlocal)): s.add((p, n.lineno))
    return s

def probe_results(files, scripts, seed=0, cov=False):
    """scripts: list of probe files. Returns {'i:probe_k': canon}, covered lines."""
    res, lines = {}, set()
    for i, s in enumerate(scripts):
        r = run(files, s, "probes", seed=seed, cov=cov)
        if r["ok"]: res.update({f"{i}:{k}": v for k, v in r["res"].items()})
        lines |= {tuple(x) for x in r.get("lines", [])}
    return res, lines

BROKEN = re.compile(r"^(OPAQUE|ABORT|EXC:(NameError|ImportError|ModuleNotFoundError|UnboundLocalError|AttributeError|SyntaxError))$")

def consensus(outs, share=0.6, least=3):
    """outs: one {probe: result} per independent blind solution. Keep a probe only where enough solutions agree on one clean result."""
    import collections
    want = {}
    for k in sorted({k for o in outs for k in o}):
        v, n = collections.Counter(o.get(k) for o in outs).most_common(1)[0]
        if v is not None and n >= max(least, share * len(outs)) and not BROKEN.match(v): want[k] = v
    return want

def informative(want, base):
    """Enough agreed checks that return real, varied values which the unchanged code does not already give."""
    val = {k: v for k, v in want.items() if not v.startswith("EXC:") and v != "NoneType:None"}
    return len(want) >= 4 and len(val) >= 3 and len(set(val.values())) >= 3 and sum(base.get(k) != v for k, v in val.items()) >= 2

def meets(files, script, want, seed=0):
    """Does the code give the agreed result on every check?"""
    r = run(files, script, "probes", seed=seed); return r["ok"] and all(r["res"].get(k) == v for k, v in want.items())

def regress(files, scripts, want, keep=None):
    """Fraction of recorded probes whose result is unchanged."""
    got, _ = probe_results(files, scripts)
    ks = [k for k in want if keep is None or k in keep]
    bad = [k for k in ks if got.get(k) != want[k]]
    return 1 - len(bad) / max(1, len(ks)), bad
