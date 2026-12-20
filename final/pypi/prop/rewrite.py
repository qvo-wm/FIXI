"""Steps 2-3. Qwen3-Coder-30B writes four kinds of rewrite per codebase; keep the first try that passes every check.
The model is never told about LM-CC or about the tasks.   python prop/rewrite.py SET [env SHARD=i/n]"""
import sys, os, ast, json, time, collections; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from concurrent.futures import ThreadPoolExecutor
from fixi_lib import prompts as P, check as K, mech as M
from fixi_lib.edits import APPLY, EditError
STYLE = {"names": P.STYLES["names_docs"], "control": P.STYLES["explicit"], "decompose": P.STYLES["decompose"],
 "combined": "Do all of the following. Improve private and local names, add accurate type hints and short docstrings. " + P.STYLES["explicit"] + " " + P.STYLES["decompose"]}
FRESH = "\n\nAnother set of probes already covers the ordinary uses. Prefer unusual but valid inputs, boundary values, empty and large inputs, repeated calls on the same object, and combinations of options."
N = 4
GOAL = """Simplify this code so that a language model finds it easier to read. The measure is taken on the code without comments and docstrings. It goes up with every surprising token and with every extra or deeper nested block, so it rewards less code, flatter code and common, predictable Python idioms. Adding lines, helpers, intermediate variables or type hints makes it worse unless they remove more than they add.
Focus for this rewrite: {focus}
Keep every existing docstring, comment and type hint on code that remains; removing them does not count as simplification."""
FOCUS = {"names": "private and local names. Replace unusual, abbreviated or inconsistent ones with the short conventional name a Python programmer would expect, and drop variables that are used only once.",
 "control": "control flow. Remove needless branches, flags, nesting and special cases; merge equivalent conditions; use guard clauses, comprehensions and standard-library helpers where they make the code shorter and flatter.",
 "decompose": "structure. Find logic that is repeated or nearly repeated and express it once; inline private helpers that are used once and add nothing; delete private code that is never used.",
 "combined": "names, control flow and structure together. Make the code as short, flat and conventional as you can."}
AIM = os.environ.get("AIM") == "lmcc"
def ask(files, style, aim=None): return P.REWRITE.format(code=P.show(files), style=GOAL.format(focus=FOCUS[style]) if (AIM if aim is None else aim) else STYLE[style], fmt=P.fmt("whole", files))
def documented(files):
    """Public functions, classes and modules -> (has docstring text, names of annotated parameters)"""
    o = {}; pub = lambda n: not n.startswith("_") or (n.startswith("__") and n.endswith("__")); norm = lambda d: " ".join((d or "").split())
    def walk(n, pre):
        for m in n.body:
            if isinstance(m, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and pub(m.name):
                f = not isinstance(m, ast.ClassDef); a = m.args if f else None
                o[pre + m.name] = (norm(ast.get_docstring(m)), {x.arg for x in a.posonlyargs + a.args + a.kwonlyargs if x.annotation} | ({"return"} if m.returns else set()) if f else set())
                if not f: walk(m, pre + m.name + ".")
    for p, s in files.items(): t = ast.parse(s); o[p] = (norm(ast.get_docstring(t)), set()); walk(t, p + ":")
    return o
def keeps_docs(old, new):
    """Every public docstring is still there, at least 80% the same, and no public type hint was dropped."""
    import difflib; a, b = documented(old), documented(new)
    return all(h <= b.get(k, ("", set()))[1] and (not d or difflib.SequenceMatcher(None, d, b.get(k, ("",))[0], autojunk=False).ratio() >= .8) for k, (d, h) in a.items())
def interface(files):
    """Public functions, classes and methods with their parameter names, kinds and whether each has a default."""
    o = {}
    def sig(f): a = f.args; return ([x.arg for x in a.posonlyargs], [x.arg for x in a.args], [x.arg for x in a.kwonlyargs], a.vararg and a.vararg.arg, a.kwarg and a.kwarg.arg, len(a.defaults), [d is not None for d in a.kw_defaults])
    pub = lambda n: not n.startswith("_") or (n.startswith("__") and n.endswith("__"))
    def walk(body, pre):
        for n in body:
            if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) and pub(n.name): o[pre + n.name] = sig(n)
            elif isinstance(n, ast.ClassDef) and pub(n.name): o[pre + n.name] = [ast.unparse(b) for b in n.bases]; walk(n.body, pre + n.name + ".")
            elif isinstance(n, (ast.Assign, ast.AnnAssign)):
                for t in (n.targets if isinstance(n, ast.Assign) else [n.target]):
                    if isinstance(t, ast.Name) and pub(t.id): o[pre + t.id] = "value"
    for p, s in files.items(): walk(ast.parse(s).body, p + ":")
    return o
def parse(files, text):
    """Reply -> files. A single file may itself contain ``` so take everything from the first fence to the last one when that is valid Python."""
    if len(files) == 1:
        import re; m = re.search(r"```[a-zA-Z]*[ \t]*\n(.*)\n[ \t]*```", text, re.S); code = m.group(1) if m else text if "```" not in text else None
        if code:
            try: ast.parse(code); return {next(iter(files)): code + "\n"}
            except (SyntaxError, ValueError): pass
    return APPLY["whole"](files, text)
def judge(c, text, fin, docs=None):
    """(reason, files): reason is 'ok' or the first check that failed. docs: require kept docstrings and type hints (default: AIM)"""
    if fin == "length": return "cut off", None
    try: f = parse(c["files"], text)
    except (EditError, SyntaxError, ValueError): return "no usable code", None
    return judge_files(c, f, docs)
def judge_files(c, f, docs=None):
    try: new = interface(f)
    except (SyntaxError, ValueError): return "no usable code", None
    if M.formatting_only(f) == M.formatting_only(c["files"]): return "no change", None
    old = interface(c["files"])
    if any(new.get(k) != v for k, v in old.items()): return "public interface", None
    if (AIM if docs is None else docs) and not keeps_docs(c["files"], f): return "dropped docs or hints", None
    for nm, sc, want in (("recorded behaviour", c["probe_scripts"], c["probes"]), ("fresh inputs", c["fresh_scripts"], c["fresh"])):
        got, _ = K.probe_results(f, sc)
        if any(got.get(k) != v for k, v in want.items()): return nm, None
    return "ok", f
def add_fresh(c, outs):
    sc = []
    for o in outs:
        code = K.code_of(o); pre, fns = K.split_functions(code, "probe", "probe_") if code else (None, [])
        if fns: sc.append(pre + "\n\n" + "\n\n".join(fns))
    R = [K.probe_results(c["files"], sc, s)[0] for s in (0, 1, 2)]; c["fresh_scripts"] = sc; c["fresh"] = {k: v for k, v in R[0].items() if R[1].get(k) == v == R[2].get(k) and not K.BROKEN.match(v)}; return c
def fresh_for(llm, C, ex):
    """Hidden check inputs, written by the teacher with a request for unusual cases; each codebase gains 'fresh_scripts' and 'fresh'."""
    G = llm.batch([P.probes(c["files"]) + FRESH for c in C], n=2, temp=0.7, mt=4096); return list(ex.map(lambda x: add_fresh(dict(x[0]), x[1]["out"]), zip(C, G)))
def rewrite_set(llm, C, aim, ex, tries=N, temp=0.8, styles=tuple(STYLE)):
    """Every valid try of every style -> ({id: {"orig": files, "style#k": files}}, report lines). C must carry fresh inputs."""
    J = [(c, s) for c in C for s in styles]; G = llm.batch([ask(c["files"], s, aim) for c, s in J], n=tries, temp=temp, mt=7000)
    def one(x): (c, s), g = x; return c["id"], s, [judge(c, o, f, aim) for o, f in zip(g["out"], g["fin"])]
    V = {c["id"]: {"orig": c["files"]} for c in C}; stat = collections.defaultdict(collections.Counter)
    for cid, s, R in ex.map(one, zip(J, G)):
        stat[s].update(r for r, _ in R); V[cid].update({f"{s}#{q}": f for q, f in enumerate(f for _, f in R if f)})
    return V, [f"{s:10s} valid for {sum(any(k.startswith(s) for k in v) for v in V.values())}/{len(C)} codebases | tries {dict(stat[s])}" for s in styles]
def main():
    from fixi_lib.llm import LLM, FIXI
    tag = sys.argv[1]; i, m = map(int, os.environ.get("SHARD", "0/1").split("/")); D = f"{FIXI}/data/prop"; C = json.load(open(f"{D}/{tag}.json"))[i::m]; t0 = time.time()
    llm = LLM("teacher", f"{D}/cache.jsonl", conc=48); ex = ThreadPoolExecutor(12)
    J = [(c, s) for c in C for s in STYLE]; G = llm.batch([P.probes(c["files"]) + FRESH for c in C], n=2, temp=0.7, mt=4096); C = list(ex.map(lambda x: add_fresh(x[0], x[1]["out"]), zip(C, G)))
    print(f"fresh inputs per codebase: median {sorted(len(c['fresh']) for c in C)[len(C)//2]}, fewest {min(len(c['fresh']) for c in C)}  {time.time()-t0:.0f}s", flush=True)
    G = llm.batch([ask(c["files"], s) for c, s in J], n=N, temp=0.8, mt=7000); t1 = time.time()
    def one(x):
        (c, s), g = x; R = [judge(c, o, f) for o, f in zip(g["out"], g["fin"])]; return c["id"], s, [r for r, _ in R], next((k for k, (r, f) in enumerate(R) if f), None), [f for _, f in R if f]
    ALL = os.environ.get("ALL"); out = tag + os.environ.get("OUT", "")
    V = {c["id"]: {"orig": c["files"]} for c in C}; stat = collections.defaultdict(collections.Counter); first = collections.Counter()
    for cid, s, rs, k, fs in ex.map(one, zip(J, G)):
        stat[s].update(rs)
        if fs: first[s] += k == 0; V[cid].update({f"{s}#{q}": f for q, f in enumerate(fs)} if ALL else {s: fs[0]})
    print(f"checked {len(J) * N} candidates in {time.time()-t1:.0f}s")
    for s in STYLE: print(f"{s:10s} valid for {sum(any(k.startswith(s) for k in v) for v in V.values())}/{len(C)} codebases (first try {first[s]}) | candidates {dict(stat[s])}")
    json.dump(V, open(f"{D}/rewrites_{out}.{i}.json", "w")); json.dump([{k: c[k] for k in ("id", "fresh_scripts", "fresh")} for c in C], open(f"{D}/fresh_{out}.{i}.json", "w")); print(f"REWRITES_DONE {time.time()-t0:.0f}s", flush=True)
if __name__ == "__main__": main()
