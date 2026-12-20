"""Turning the user's code into codebase records, adding recorded behaviour (probes), feature tasks and a fixed split.

A codebase record: {"id": str, "files": {relative path: source}, optional "probe_scripts": [str], "probes": {key: result}}.
Accepted inputs, in [data] codebases:
- a .json file holding a list of records, or a .jsonl file with one record per line ("id" optional);
- a folder: each sub-folder is one codebase (all .py files under it, tests left out) and each top-level .py file is a one-file codebase."""
import os, re, json, random, hashlib

def _id(files): return hashlib.sha256(json.dumps(sorted(files.items())).encode()).hexdigest()[:16]
def _is_test(rel): parts = rel.split("/"); return any(p in ("tests", "test") for p in parts[:-1]) or parts[-1].startswith("test_") or parts[-1] == "conftest.py"

def from_folder(root):
    out = []
    for name in sorted(os.listdir(root)):
        p = os.path.join(root, name)
        if os.path.isdir(p) and not name.startswith("."):
            files = {}
            for d, sub, fs in os.walk(p):
                sub[:] = sorted(s for s in sub if not s.startswith((".", "__pycache__")))
                for f in sorted(fs):
                    rel = os.path.relpath(os.path.join(d, f), p).replace(os.sep, "/")
                    if f.endswith(".py") and not _is_test(rel): files[rel] = open(os.path.join(d, f), encoding="utf-8").read()
            if files: out.append({"id": name, "files": files})
        elif name.endswith(".py"): out.append({"id": name[:-3], "files": {name: open(p, encoding="utf-8").read()}})
    return out

def from_file(path):
    from pipeline.config import jopen
    with jopen(path) as fh: R = [json.loads(l) for l in fh if l.strip()] if path.endswith(".jsonl") else json.load(fh)
    for r in R:
        if not isinstance(r.get("files"), dict): raise ValueError(f"{path}: every record needs 'files': {{path: source}}")
        r.setdefault("id", _id(r["files"]))
    return R

def load(cfg):
    """All codebases named in [data], parsed and size-filtered -> (records, report lines)"""
    import ast
    R, seen, why = [], set(), {"duplicate id": 0, "does not parse": 0, "too long": 0}
    for src in cfg["data"]["codebases"]:
        for r in (from_folder(src) if os.path.isdir(src) else from_file(src)):
            r["id"] = re.sub(r"[^A-Za-z0-9._-]", "_", str(r["id"]))
            if r["id"] in seen: why["duplicate id"] += 1; continue
            try: [ast.parse(s) for s in r["files"].values()]
            except (SyntaxError, ValueError): why["does not parse"] += 1; continue
            if sum(1 for s in r["files"].values() for l in s.splitlines() if l.strip()) > cfg["data"]["max_lines"]: why["too long"] += 1; continue
            seen.add(r["id"]); R.append(r)
    return R, [f"{len(R)} codebases loaded; skipped: {why}"]

def add_probes(llm, C, ex):
    """Recorded behaviour for codebases that have none: the teacher writes probe calls, kept only if they give the same result on three runs
    (the method of scripts/author.py)."""
    from fixi_lib import prompts as P, check as K
    need = [c for c in C if not c.get("probes")]
    if not need: return C
    G = llm.batch([P.probes(c["files"]) for c in need], n=2, temp=0.7, mt=4096)
    def one(x):
        c, g = x; sc = []
        for o in g["out"]:
            code = K.code_of(o); pre, fns = K.split_functions(code, "probe", "probe_") if code else (None, [])
            if fns: sc.append(pre + "\n\n" + "\n\n".join(fns))
        r0, cov = K.probe_results(c["files"], sc, 0, True); r1, _ = K.probe_results(c["files"], sc, 1); r2, _ = K.probe_results(c["files"], sc, 2)
        want = {k: v for k, v in r0.items() if v not in ("OPAQUE", "ABORT") and not re.match(r"EXC:(NameError|ImportError|ModuleNotFoundError|UnboundLocalError)", v) and r1.get(k) == v == r2.get(k)}
        ex_lines = K.exec_lines(c["files"]); return dict(c, probe_scripts=sc, probes=want, coverage=round(len(cov & ex_lines) / max(1, len(ex_lines)), 3))
    done = {c["id"]: c for c in ex.map(one, zip(need, G))}; return [done.get(c["id"], c) for c in C]

def enough(cfg, c):
    """Enough recorded behaviour to tell a changed rewrite apart. Codebases that came with probes are trusted as given."""
    return len(c.get("probes", {})) >= cfg["data"]["min_probes"] and c.get("coverage", 1.0) >= cfg["data"]["min_coverage"]

def add_tasks(llm, C, ex):
    """Feature tasks written by the teacher and checked by agreement between blind solutions (fixi_lib.tasks)."""
    from fixi_lib.tasks import round_
    T = round_(llm, ex, C, {})
    for i, t in enumerate(T): t["tid"] = f"{t['cb'][:12]}_{i}"
    return [t for t in T if t["good"]]

def split(cfg, ids):
    """{train, val, test: [ids]} from split_file, or a seeded random split (counts or fractions)."""
    d = cfg["data"]
    if d["split_file"]:
        from pipeline.config import jload; S = jload(d["split_file"]); S = {k: [i for i in S.get(k, []) if i in set(ids)] for k in ("train", "val", "test")}
        if set().union(*map(set, S.values())) != set(ids): print(f"note: {len(set(ids) - set().union(*map(set, S.values())))} codebases are not in the split file and are left out")
        return S
    ids = sorted(ids); random.Random(d["seed"]).shuffle(ids); n = lambda x: int(x) if x >= 1 else round(x * len(ids))
    t, v = n(d["test"]), n(d["val"])
    if t + v >= len(ids): raise ValueError(f"only {len(ids)} usable codebases: too few for test={t} and val={v}")
    return {"test": ids[:t], "val": ids[t:t + v], "train": ids[t + v:]}

def read_extra(results, ids_file=""):
    """Rewrites made elsewhere (a zip or folder with output/<name>/<files>) -> {codebase id: files}.
    ids_file maps each <name> to a codebase id (the kit's NAME.ids.json); without it <name> is the id."""
    import zipfile
    ids = json.load(open(ids_file)) if ids_file else None; out = {}
    if os.path.isdir(results): items = [(os.path.relpath(os.path.join(d, f), results).replace(os.sep, "/"), os.path.join(d, f)) for d, _, fs in os.walk(results) for f in fs]
    else: z = zipfile.ZipFile(results); items = [(i.filename, i) for i in z.infolist()]
    for name, ref in items:
        m = re.search(r"(?:^|/)output/([^/]+)/(.+\.py)$", name)
        if not m or (ids is not None and m[1] not in ids): continue
        src = open(ref, encoding="utf-8").read() if isinstance(ref, str) else z.read(ref).decode()
        out.setdefault(ids[m[1]] if ids is not None else m[1], {})[m[2]] = src
    return out
