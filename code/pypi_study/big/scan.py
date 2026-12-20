"""Step 1a. Find PyPI source packages of 2,000-8,000 lines that ship tests. Parses only; runs nothing.
python scan.py START N OUT.jsonl"""
import warnings; warnings.filterwarnings("ignore")
import ast, base64, hashlib, io, json, os, re, sys, tarfile, time, collections
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from concurrent.futures import ThreadPoolExecutor, as_completed
from scripts.collect import get, nonblank, OKLIC, BADLIC, STD
LO, HI, MINFILES = 2000, 8000, 10
COMMON = set("typing_extensions six attr attrs packaging more_itertools sortedcontainers click yaml dateutil tomli tomlkit pytz jinja2 markupsafe pygments colorama tabulate wrapt decorator requests pydantic numpy rich lark pyparsing multidict".split())
TESTDEPS = set("pytest hypothesis parameterized pytest_mock pytest_asyncio freezegun mock".split())
NOTPKG = re.compile(r"^(tests?|testing|docs?|examples?|samples?|benchmarks?|scripts?|tools?|build|dist)$", re.I)
ISTEST = re.compile(r"(^|/)(tests?|testing)/|(^|/)(test_[^/]*|[^/]*_tests?|conftest|tests?)\.py$", re.I)
NATIVE = re.compile(r"\.(c|cc|cpp|pyx|pxd|rs|so|pyd|f90|go)$")

def hard_imports(src):
    """Top-level modules that must import for the file to load (imports inside try blocks or functions are optional)."""
    out = set()
    def walk(body):
        for n in body:
            if isinstance(n, ast.Import): out.update(a.name.split(".")[0] for a in n.names)
            elif isinstance(n, ast.ImportFrom) and not n.level and n.module: out.add(n.module.split(".")[0])
            elif isinstance(n, ast.ClassDef): walk(n.body)
            elif isinstance(n, (ast.If, ast.With)) and not (isinstance(n, ast.If) and "TYPE_CHECKING" in ast.dump(n.test)): walk(n.body)
    walk(ast.parse(src).body); return out

HEAVY = re.compile(r"^(torch|tensorflow|jax|keras|pandas|scipy|scikit|sklearn|matplotlib|opencv|pyqt|pyside|boto|google-cloud|grpcio|pyspark|selenium|playwright|django|transformers|numba|llvmlite|pyarrow|polars|spacy|nltk|bokeh|plotly|ray|dask|apache)", re.I)
def untar(b):
    F = {}
    with tarfile.open(fileobj=io.BytesIO(b), mode="r:gz") as t:
        for m in t:
            n = m.name.split("/", 1)[-1] if "/" in m.name else ""
            if m.isfile() and n and m.size < 300_000 and ".." not in n.split("/") and not n.startswith("/"): F[n] = t.extractfile(m).read()
    return F

def look(F, requires):
    """Apply the size, layout, test and dependency rules to {path: bytes}."""
    py = {}
    for n, d in F.items():
        if n.endswith(".py"):
            try: py[n] = d.decode("utf-8")
            except UnicodeDecodeError: pass
    pk = {os.path.dirname(n) for n in py if n.endswith("/__init__.py")}
    tops = [d for d in pk if os.path.dirname(d) not in pk and not any(NOTPKG.match(x) for x in d.split("/"))]
    size = {d: sum(nonblank(s) for n, s in py.items() if n.startswith(d + "/") and not ISTEST.search(n)) for d in tops}
    if not size: return "no_package", None
    top = max(size, key=size.get); loc = size[top]; name = top.split("/")[-1]
    if not LO <= loc <= HI: return "loc", None
    if sum(size.values()) > 1.1 * loc: return "multi", None
    if any(NATIVE.search(n) for n in F if n.startswith(top + "/")): return "native", None
    src = {n: s for n, s in py.items() if n.startswith(top + "/") and not ISTEST.search(n)}
    if sum(nonblank(s) >= 10 for s in src.values()) < MINFILES: return "few_files", None
    if name in COMMON | TESTDEPS | STD: return "name", None
    need = set()
    for s in src.values():
        try: need |= hard_imports(s)
        except SyntaxError: return "syntax", None
    extra = need - STD - COMMON - {name}
    if extra and (not requires or any(HEAVY.match(r) for r in requires)): return "deps", None
    tests = {n: s for n, s in py.items() if ISTEST.search(n)}
    if sum(len(re.findall(r"^\s*(?:async )?def test", s, re.M)) for s in tests.values()) < 40: return "few_tests", (top, src)
    tdirs = {n.split("/")[0] for n in tests if not n.startswith(top + "/") and "/" in n} - {top.split("/")[0]}
    keep = {n: d for n, d in F.items() if n.startswith(top + "/") or n.split("/")[0] in tdirs or n in tests}
    if sum(map(len, keep.values())) > 4_000_000: return "bulky", None
    return "ok", dict(top=top, name=name, loc=loc, nfiles=len(src), src=sorted(src), tests=sorted(tests), requires=requires if extra else [],
        files={n: (d.decode() if n in py else "b64:" + base64.b64encode(d).decode()) for n, d in keep.items()})

def github(i):
    for u in [*(i.get("project_urls") or {}).values(), i.get("home_page") or ""]:
        m = re.match(r"https?://(?:www\.)?github\.com/([\w.-]+)/([\w.-]+)", u or "")
        if m and m.group(1) not in ("sponsors", "orgs"): return m.group(1), m.group(2).removesuffix(".git")

def one(item):
    p = item["project"]
    try:
        j = json.loads(get(f"https://pypi.org/pypi/{p}/json")); i = j["info"]; v = i["version"]
        lic = " ; ".join([str(i.get("license_expression") or ""), str(i.get("license") or "")[:200]] + [c for c in i.get("classifiers") or [] if c.startswith("License")])
        if not OKLIC.search(lic) or BADLIC.search(lic): return "license", None
        req = [r.split(";")[0].strip() for r in i.get("requires_dist") or [] if "extra ==" not in r and not re.search(r"python_version\s*<|sys_platform|platform_system", r)]
        u = [u for u in j["urls"] if u["packagetype"] == "sdist" and u["filename"].endswith((".tar.gz", ".tgz"))]; F = None; st = "no_sdist"; r = None; url = None; up = (j["urls"] or [{}])[0].get("upload_time", "")[:10]
        if u:
            u = u[0]
            if not 15_000 < u["size"] < 3_000_000: return "size", None
            b = get(u["url"])
            if hashlib.sha256(b).hexdigest() != u["digests"]["sha256"]: return "hash", None
            F = untar(b); st, r = look(F, req); url = u["url"]
        if st in ("few_tests", "no_sdist") and github(i):
            o, g = github(i)
            for tag in (f"v{v}", v, f"{p}-{v}", f"{p}-v{v}", f"release-{v}"):
                url2 = f"https://codeload.github.com/{o}/{g}/tar.gz/refs/tags/{tag}"
                try: b = get(url2, 12_000_001)
                except Exception: continue
                if len(b) > 12_000_000: return "gh_big", None
                G = untar(b)
                if F and r:                              # package code from PyPI, tests from the matching release
                    top, src = r; G = {n: d for n, d in G.items() if ISTEST.search(n) and not n.startswith(top + "/")} | {n: d for n, d in F.items() if n.startswith(top + "/")}
                st, r = look(G, req); st = "gh_" + st if st != "ok" else st; url = url2; break
            else: return st + "_notag", None
        if st != "ok": return st, None
        r.update(id=hashlib.sha256((p + v).encode()).hexdigest()[:10], project=p, rank=item["rank"], version=v, license=lic[:200], uploaded=up, url=url); return "ok", r
    except Exception as e: return "err_" + type(e).__name__, None

if __name__ == "__main__":
    a, n, out = int(sys.argv[1]), int(sys.argv[2]), sys.argv[3]; here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    items = json.load(open(here + "/configs/pypi_sample.json"))[a:a + n]; st = collections.Counter(); t0 = time.time(); k = 0
    with open(out, "w") as f, ThreadPoolExecutor(24) as ex:
        for q in as_completed([ex.submit(one, i) for i in items]):
            s, r = q.result(); st[s] += 1
            if r: f.write(json.dumps(r) + "\n"); f.flush()
            k += 1
            if k % 1000 == 0: print(k, round(time.time() - t0), "s", st["ok"], "ok", flush=True)
    print("SCANNED", k, round(time.time() - t0), "s", dict(st.most_common()))
