"""Collect small self-contained codebases from pure-Python wheels. Parses only; never imports or runs package code.
A codebase is {relative_path: source}: either one standalone module or a whole small package."""
import warnings; warnings.filterwarnings("ignore")
import ast, io, json, random, re, sys, time, urllib.request, zipfile, hashlib
from concurrent.futures import ThreadPoolExecutor, ProcessPoolExecutor, as_completed
LO, HI, MAX_WHEEL = 100, 400, 1_500_000
OKLIC = re.compile(r"\b(MIT|BSD|Apache|ISC|Python Software Foundation|Unlicense|0BSD)\b", re.I)
BADLIC = re.compile(r"GPL|Proprietary|Commercial|Creative Commons|CC-BY", re.I)
BANNED = set("""socket ssl subprocess threading multiprocessing asyncio ctypes tkinter urllib http ftplib smtplib signal
select selectors socketserver webbrowser curses pty fcntl termios resource winreg msvcrt sqlite3 logging argparse optparse
cffi concurrent random secrets uuid time platform getpass os sys shutil tempfile glob pathlib site pip importlib
inspect ast dis gc weakref pickle shelve imp pkgutil distutils unittest doctest pdb trace traceback warnings_ __main__ contextvars queue sched""".split())
SKIP = re.compile(r"(^|/)(tests?|testing|docs?|examples?|_vendor|vendor|vendored|third_party|migrations|setup|conftest|__main__|_version|version|_?compat)(/|\.py$|_)", re.I)
STD = set(sys.stdlib_module_names)

def get(url, n=None):
    req = urllib.request.Request(url, headers={"User-Agent": "research-collector/1.0"})
    with urllib.request.urlopen(req, timeout=15) as f: return f.read(n) if n else f.read()

def nonblank(s): return sum(1 for l in s.splitlines() if l.strip())

def analyse(src, pkg_files=None):
    """Return stats if src is usable, else None. Relative imports allowed only inside a whole-package codebase."""
    try: t = ast.parse(src)
    except Exception: return None
    for n in ast.walk(t):
        if isinstance(n, ast.Import): mods = [a.name.split(".")[0] for a in n.names]
        elif isinstance(n, ast.ImportFrom):
            if n.level: 
                if pkg_files is None: return None
                continue
            mods = [n.module.split(".")[0]]
            if pkg_files is not None and mods[0] == pkg_files: continue
        elif isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id in ("exec","eval","open","input","__import__","compile"): return None
        elif isinstance(n, (ast.AsyncFunctionDef, ast.Await)): return None
        else: continue
        if any(m not in STD or m in BANNED for m in mods): return None
    funcs = [n for n in ast.walk(t) if isinstance(n, ast.FunctionDef)]
    pub = [f for f in funcs if not f.name.startswith("_")]
    stm = sum(isinstance(n, ast.stmt) for n in ast.walk(t))
    br = sum(isinstance(n, (ast.If, ast.For, ast.While, ast.Try, ast.IfExp, ast.comprehension, ast.BoolOp)) for n in ast.walk(t))
    infn = sum((f.end_lineno - f.lineno + 1) for n in t.body for f in ([n] if isinstance(n, ast.FunctionDef) else n.body if isinstance(n, ast.ClassDef) else []) if isinstance(f, ast.FunctionDef))
    return dict(pub=len(pub), stm=stm, branches=br, infn=infn)

def one(item):
    p = item["project"]
    try:
        j = json.loads(get(f"https://pypi.org/pypi/{p}/json")); i = j["info"]
        lic = " ; ".join([str(i.get("license_expression") or ""), str(i.get("license") or "")[:200]] + [c for c in i.get("classifiers") or [] if c.startswith("License")])
        if not OKLIC.search(lic) or BADLIC.search(lic): return "license", []
        w = [u for u in j["urls"] if u["packagetype"] == "bdist_wheel" and u["filename"].endswith("-none-any.whl")]
        if not w: return "no_wheel", []
        u = w[0]
        if u["size"] > MAX_WHEEL: return "big", []
        b = get(u["url"])
        if hashlib.sha256(b).hexdigest() != u["digests"]["sha256"]: return "hash", []
        z = zipfile.ZipFile(io.BytesIO(b)); files = {}
        for zi in z.infolist():
            if zi.filename.endswith(".py") and zi.file_size < 200_000 and ".data/" not in zi.filename:
                try: files[zi.filename] = z.read(zi).decode("utf-8")
                except Exception: pass
        cands = []
        tops = {}
        for f in files: tops.setdefault(f.split("/")[0], []).append(f)
        for top, fs in tops.items():          # whole small package, several files
            fs = [f for f in fs if files[f].strip()]
            tot = sum(nonblank(files[f]) for f in fs)
            if len(fs) >= 2 and LO <= tot <= HI:
                a = [analyse(files[f], top) for f in fs]
                if all(a): cands.append(("package", {f: files[f] for f in fs}, {k: sum(x[k] for x in a) for k in a[0]}))
        if not cands:
            for f, s in files.items():
                if SKIP.search(f) or f.endswith("__init__.py") and "/" in f and len(files) > 1: continue
                if LO <= nonblank(s) <= HI:
                    a = analyse(s)
                    if a: cands.append(("module", {f.split("/")[-1] if not f.endswith("__init__.py") else f.split("/")[0] + ".py": s}, a))
        out = []
        for kind, fs, a in cands:
            loc = sum(nonblank(s) for s in fs.values())
            if a["pub"] >= 4 and a["branches"] >= 12 and a["infn"] >= 0.5 * loc:
                out.append(dict(project=p, rank=item["rank"], version=i["version"], license=lic[:200], uploaded=u["upload_time"][:10], url=u["url"], kind=kind, loc=loc, stats=a, files=fs))
        if not out: return "no_module", []
        out.sort(key=lambda o: -o["stats"]["branches"])
        return "ok", out[:1]                  # at most one codebase per project
    except Exception as e: return "err_" + type(e).__name__, []

if __name__ == "__main__":
    sample, out, n, budget = sys.argv[1], sys.argv[2], int(sys.argv[3]), float(sys.argv[4])
    start = int(sys.argv[5]) if len(sys.argv) > 5 else 0; items = json.load(open(sample))[start:start + n]; t0 = time.time(); stat = {}; rows = []; seen = set()
    ex = ThreadPoolExecutor(16); futs = [ex.submit(one, i) for i in items]
    try:
        for f in as_completed(futs, timeout=budget):
            s, r = f.result(); stat[s] = stat.get(s, 0) + 1
            for o in r:
                h = hashlib.sha256(re.sub(r"\s+", "", "".join(o["files"].values())).encode()).hexdigest()[:16]
                if h not in seen: seen.add(h); o["id"] = h; rows.append(o)
    except TimeoutError: print("budget reached")
    ex.shutdown(wait=False, cancel_futures=True)
    rows.sort(key=lambda o: o["id"])
    with open(out, "w") as f:
        for o in rows: f.write(json.dumps(o) + "\n")
    print(len(rows), "codebases", round(time.time() - t0), "s", stat, {k: sum(o["kind"] == k for o in rows) for k in ("module", "package")})
