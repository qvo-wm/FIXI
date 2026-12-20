"""Step 2c. Find hidden tests that check something the request does not say.
For each task the model writes 5 solutions with the right file already shown. A test that every solution fails is judged against the request:
unstated -> the request is clarified once and re-checked; still unstated -> the test is dropped. Tests that are stated but hard are KEPT.
python calib.py IN.json OUT.json      env SHARD=i/n (by package)"""
import sys, os, json, re, asyncio, collections, time; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from concurrent.futures import ThreadPoolExecutor
from fixi_lib import box as B
from fixi_lib.edits import APPLY
from big.chat import client
from big.requests_ import key, only
N = 5
ONE = """You work on the Python package `{pkg}`. This is the file `{path}`, where the change belongs:
```python
{code}
```

Make this change:
{req}

Reply with one short Python code block containing ONLY {what}, plus any new imports. Do not repeat any existing code of the file: it is kept automatically. If something must be importable from the top-level package, that export is added for you."""
JUDGE = """A developer gets this change request for the Python package `{pkg}`. They can read the package's code but not the tests.

REQUEST:
{req}

REFERENCE (hidden from the developer):
```python
{code}
```

HIDDEN TEST:
```python
{test}
```

Five independent solutions written from the request all failed this test, for example with:
{err}

Is what this test expects stated in the request, or is it the only reasonable reading of the request together with the existing code? A hard but stated requirement counts as stated. Only externally visible behaviour matters: how to implement it, or which existing internals to use, never needs to be stated. Reply with one line, either
STATED
or
UNSTATED: <the exact expected behaviour that the request should say>"""
REVISE = """Here is a change request for the Python package `{pkg}`:

{req}

Rewrite it so that it also states these points clearly and exactly:
{miss}

Keep everything else that is correct. Never mention file names, module paths, private helpers, tests or implementation details. At most 320 words. Reply with the request only."""
def export(c, f, files):
    if f["kind"] == "method": return files
    i = c["top"] + "/__init__.py"; mod = (c["name"] + "." + f["file"][len(c["top"])+1:-3].replace("/", ".")).removesuffix(".__init__"); s = files[i]
    return files if mod == c["name"] or re.search(r"import[^\n]*\b%s\b" % f["name"], s) else {**files, i: s.rstrip("\n") + f"\nfrom {mod} import {f['name']}\n"}
def what(f): return f"the new `{f['name']}` {'method, inside a statement `class ' + f['cls'] + ':`' if f['kind'] == 'method' else f['kind']} and any new helpers it needs"
def shown(c, f, cap=70000):
    """The file the change belongs to; very long files are cut to their start and the part around the class or the end."""
    s = c["src"][f["file"]]
    if len(s) <= cap: return s
    i = s.find(f"class {f['cls']}") if f["cls"] else len(s); i = max(0, min(i, len(s) - cap // 2)); return s[:cap // 2] + "\n\n# ... (part of the file not shown) ...\n\n" + s[max(cap // 2, i):max(cap // 2, i) + cap // 2]
def code_of(f, out):
    """The model often writes a bare method: put it into its class."""
    import ast, textwrap
    m = re.search(r"```[a-zA-Z]*[ \t]*\n(.*?)\n?```", out, re.S); t = textwrap.dedent(m.group(1) if m else out)
    if f["kind"] == "method":
        try: T = ast.parse(t)
        except SyntaxError: T = None
        if T is None or not any(isinstance(n, ast.ClassDef) for n in T.body):
            L = t.split("\n"); imp = [l for l in L if re.match(r"(from|import) ", l)]; t = "\n".join(imp) + f"\nclass {f['cls']}:\n" + textwrap.indent("\n".join(l for l in L if l not in imp), "    ")
    return "```python\n" + t + "\n```"
def test_src(f, t):
    import ast
    p, r = t.split("::", 1); q = r.split("[")[0].split("::"); s = f["hidden"][p]; T = ast.parse(s).body
    for x in q[:-1]: T = next(n for n in T if isinstance(n, ast.ClassDef) and n.name == x).body
    n = next(n for n in T if getattr(n, "name", "") == q[-1]); a = min([n.lineno] + [d.lineno for d in n.decorator_list]); return "\n".join(s.splitlines()[a-1:n.end_lineno])[:3500]
def trial(c, f, out):
    """Run hidden tests on one solution -> ({test function: passed all cases}, errors)"""
    ids = f["hidden_ids"]; none = {key(t): False for t in ids}
    try: src = export(c, f, {**c["src"], **APPLY["defs"]({f["file"]: c["src"][f["file"]]}, code_of(f, out))})
    except Exception as e: return None, {}
    d = B.newdir(); o = B.newdir()
    try:
        B.write({**c["other"], **c["vis"], **f["hidden"], **src}, d); open(o + "/e.ini", "w").write("[pytest]\nasyncio_mode = auto\n")
        rc, t = B.box(["/py/bin/python3", "-m", "pytest", "-q", "-p", "no:cacheprovider", "-c", "/o/e.ini", "--rootdir", "/w", "--tb=short", "-rA", "-W", "ignore", *sorted(f["hidden"])], d, os.path.dirname(c["top"]), 60, out=o, dep=B.depdir(c))
        ok = set(re.findall(r"^PASSED (\S.*)$", t, re.M)); ok = {x.strip() for x in ok}; res = dict(none); bad = collections.defaultdict(int)
        for i in ids: bad[key(i)] += i not in ok
        res = {k: v == 0 for k, v in bad.items()}; errs = {}
        for m in re.finditer(r"^_{3,} (\S+) _{3,}$(.*?)(?=^_{3,} |^={3,})", t, re.M | re.S): errs.setdefault(m.group(1).split("[")[0].replace(".", "::"), "\n".join(re.findall(r"^E\s+.*$", m.group(2), re.M)[:8])[:700])
        return res, errs
    finally: B.rmdir(d); B.rmdir(o)
async def main():
    i, m = map(int, os.environ.get("SHARD", "0/1").split("/")); C = json.load(open(sys.argv[1]))[i::m]; cl = client(); sem = asyncio.Semaphore(32); ex = ThreadPoolExecutor(10); loop = asyncio.get_running_loop(); st = collections.Counter(); t0 = time.time(); [B.depdir(c) for c in C]
    async def ask(p, n, temp, mt, seed=0):
        async with sem:
            try: r = await cl.chat.completions.create(model="teacher", messages=[{"role": "user", "content": p}], n=n, temperature=temp, max_tokens=mt, seed=seed)
            except Exception as e:
                if "context" in str(e) or "400" in str(e)[:40]: return []
                raise
        return [x.message.content or "" for x in r.choices]
    async def one(c, f):
        f["calib"] = []; n0 = len(f["hidden_ids"])
        for rnd in range(2):
            G = await ask(ONE.format(pkg=c["name"], path=f["file"], code=shown(c, f), req=f["request"], what=what(f)), N, .7, 3500, rnd)
            R = [x for x in await asyncio.gather(*[loop.run_in_executor(ex, trial, c, f, g) for g in G]) if x[0] is not None]
            if len(R) < 3: st["no_solutions"] += 1; f["calib"].append(dict(n=len(R))); break
            names = sorted({key(t) for t in f["hidden_ids"]}); fail = [k for k in names if not any(r[0].get(k) for r in R)]; f["calib"].append(dict(n=len(R), solved=sum(all(r[0].values()) for r in R), allfail=len(fail), tests=len(names)))
            if not fail: break
            async def judge(k):
                e = next((r[1][k] for r in R if r[1].get(k)), "assertion failed"); a = await ask(JUDGE.format(pkg=c["name"], req=f["request"], code=f["code"][:8000], test=test_src(f, next(t for t in f["hidden_ids"] if key(t) == k)), err=e), 1, 0, 300)
                z = re.search(r"UNSTATED:?\s*(.*)", a[0] if a else "", re.S); return k, z.group(1).strip()[:500] if z else None
            U = {k: z for k, z in await asyncio.gather(*[judge(k) for k in fail]) if z}; f["calib"][-1]["unstated"] = U
            if not U: break
            if rnd == 0:
                a = await ask(REVISE.format(pkg=c["name"], req=f["request"], miss="\n".join("- " + z for z in dict.fromkeys(U.values()))[:4000]), 1, .2, 1500)
                stems = {p.split("/")[-1] for p in c["src"]} - {"__init__.py"}
                if a and a[0].strip() and not any(h in a[0] for h in f["helpers"]) and not any(x in a[0] for x in stems): f["request0"], f["request"] = f["request"], a[0].strip(); st["revised"] += 1; continue
            f["hidden_ids"] = [t for t in f["hidden_ids"] if key(t) not in U]; st["tests_dropped"] += n0 - len(f["hidden_ids"]); break
        if len(f["hidden_ids"]) < max(1, .4 * n0): st["task_dropped"] += 1; return None
        s = f["calib"][-1]; st["tasks"] += 1; st["oneshot_solved"] += bool(s.get("solved")); return f
    out = []
    R = await asyncio.gather(*[asyncio.gather(*[one(c, f) for f in c["feats"]]) for c in C])
    for c, fs in zip(C, R): c["feats"] = [f for f in fs if f]; out.append(c)
    json.dump(out, open(sys.argv[2], "w")); print("CALIB", len(out), "packages", sum(len(c["feats"]) for c in out), "tasks", dict(st), round(time.time() - t0), "s")
if __name__ == "__main__": asyncio.run(main())
