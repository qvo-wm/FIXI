"""Step 3. Coding agent: the model searches, reads, edits and runs code in a sandboxed copy of a package, then hidden tests decide.
python agent.py TASKS.json OUT.jsonl ATTEMPTS [versions, comma separated]     env: CONC, SHARD=i/n, MAXTASKS, ORDER_SEED
TASKS packages may carry c["versions"] = {name: {path: source}}; "orig" is the package as given."""
import sys, os, json, asyncio, time, collections, hashlib, random; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from fixi_lib import box as B
TURNS, CTX, READ, OUTC = 40, 38000, 200, 4000
SYS = """You are a software engineer working in a Python repository. Use the tools to find the relevant code, make the requested change, and check that it works. The repository root is /w. There is no internet access and you cannot install packages. Keep all existing behaviour unchanged. You have at most {turns} steps. When the change is complete, reply with a short summary and no tool call."""
def T(name, desc, **props):
    req = [k for k, v in props.items() if not v.pop("opt", False)]; return {"type": "function", "function": {"name": name, "description": desc, "parameters": {"type": "object", "properties": props, "required": req}}}
S = lambda d, **k: {"type": "string", "description": d, **k}; I = lambda d, **k: {"type": "integer", "description": d, **k}
TOOLS = [T("list_files", "List the files under a directory.", path=S("Directory relative to the repository root, '.' for everything")),
 T("search", "Search file contents with an extended regular expression. Returns path:line: text.", pattern=S("Regular expression"), path=S("File or directory to search, default '.'", opt=True)),
 T("read_file", f"Read up to {READ} lines of a file, with line numbers.", path=S("File path"), start=I("First line, default 1", opt=True), end=I("Last line", opt=True)),
 T("edit_file", "Replace one exact piece of text in a file. old_text must occur exactly once.", path=S("File path"), old_text=S("Exact existing text, without line numbers"), new_text=S("Replacement text")),
 T("create_file", "Create a new file, or overwrite one completely.", path=S("File path"), content=S("Full content")),
 T("run", "Run a shell command in the repository root, for example python -c '...' or python -m pytest tests/test_x.py -q. Limit 60 seconds.", command=S("Command"))]
def clip(s, n=OUTC): return s if len(s) <= n else s[:n//2] + f"\n... [{len(s)-n} characters cut] ...\n" + s[-n//2:]
class Repo:
    def __init__(s, c, src):
        s.c, s.d, s.dep = c, B.newdir(), B.depdir(c); s.root = os.path.dirname(c["top"]); B.write({**c["other"], **c["vis"], **src}, s.d); s.read, s.edits = [], []
    def path(s, p):
        p = str(p or "."); p = p[3:] if p.startswith("/w/") else "." if p == "/w" else p; q = os.path.realpath(os.path.join(s.d, p))
        if q != s.d and not q.startswith(s.d + "/"): raise ValueError("path is outside the repository")
        return q
    def rel(s, q): return os.path.relpath(q, s.d)
    def sh(s, args, t=60): return B.box(args, s.d, s.root, t, dep=s.dep)
    def call(s, name, a):
        try:
            if name == "list_files":
                q = s.path(a.get("path")); L = sorted(s.rel(os.path.join(x, f)) for x, ds, fs in os.walk(q) for f in fs if "__pycache__" not in x); return "\n".join(L[:300]) + (f"\n... {len(L)-300} more" if len(L) > 300 else "") or "(empty)"
            if name == "search":
                rc, o = s.sh(["/usr/bin/grep", "-rnIE", "--exclude-dir=__pycache__", "-e", str(a["pattern"]), "--", s.rel(s.path(a.get("path")))], 20); L = [l[:240] for l in o.splitlines()]
                return "\n".join(L[:60]) + (f"\n... {len(L)-60} more matches" if len(L) > 60 else "") or "no matches"
            if name == "read_file":
                q = s.path(a["path"]); L = open(q, errors="replace").read().splitlines(); i = max(1, int(a.get("start") or 1)); j = min(len(L), int(a.get("end") or i + READ - 1), i + READ - 1); s.read.append(s.rel(q))
                return "\n".join(f"{k}\t{L[k-1][:400]}" for k in range(i, j + 1)) + (f"\n[file has {len(L)} lines]" if j < len(L) or i > 1 else "") or "(empty)"
            if name == "edit_file":
                q = s.path(a["path"]); t = open(q).read(); n = t.count(a["old_text"]) if a["old_text"] else 0
                if n != 1: return f"error: old_text occurs {n} times, it must occur exactly once"
                open(q, "w").write(t.replace(a["old_text"], a["new_text"])); s.edits.append(s.rel(q)); return "ok"
            if name == "create_file":
                q = s.path(a["path"]); os.makedirs(os.path.dirname(q), exist_ok=True); open(q, "w").write(a["content"]); s.edits.append(s.rel(q)); return "ok"
            if name == "run":
                rc, o = s.sh(["/usr/bin/bash", "-c", str(a["command"])]); return clip(o) + f"\n[exit code {rc if rc is not None else 'timeout'}]"
            return "error: unknown tool"
        except Exception as e: return f"error: {type(e).__name__}: {str(e).replace(s.d, '/w')[:300]}"
    def package(s):
        out = {}; t = os.path.join(s.d, s.c["top"])
        for x, ds, fs in os.walk(t):
            for f in fs:
                q = os.path.join(x, f)
                if "__pycache__" in x or os.path.islink(q) or os.path.getsize(q) > 2_000_000 or not q.endswith(".py"): continue
                try: out[s.rel(q)] = open(q).read()
                except UnicodeDecodeError: pass
        return out
def grade(c, f, pkg):
    """Fresh copy: the agent's package code, original visible tests, hidden tests. Pass = every hidden and visible test passes."""
    d = B.newdir(); dep = B.depdir(c)
    try:
        B.write({**c["other"], **c["vis"], **f["hidden"], **pkg}, d); r = B.pytest(d, c["top"], sorted(f["hidden"]), 90, dep=dep)["rec"]; h = [r.get(t, {}).get("o") == "passed" for t in f["hidden_ids"]]
        B.write(c["vis"], d); vt = [p for p in c["vis"] if not p.endswith(("conftest.py", "__init__.py"))]; r = B.pytest(d, c["top"], vt, 120, dep=dep)["rec"]; v = [r.get(t, {}).get("o") == "passed" for t in c["visible_ids"]]
        return dict(ok=all(h) and all(v), hid=[sum(h), len(h)], vis=[sum(v), len(v)])
    finally: B.rmdir(d)
async def solve(cl, c, f, ver, src, k, ex):
    loop = asyncio.get_running_loop(); go = lambda fn, *a: loop.run_in_executor(ex, fn, *a); R = await go(Repo, c, src); t0 = time.time()
    M = [{"role": "system", "content": SYS.format(turns=TURNS)}, {"role": "user", "content": f["request"]}]; pt = ct = 0; end = "turns"; calls = collections.Counter(); first = None; nudge = 0; seed = int(hashlib.sha256(f"{f['id']}|{ver}|{k}".encode()).hexdigest()[:7], 16); turn = 0
    try:
        for turn in range(1, TURNS + 1):
            try: r = await cl.chat.completions.create(model="teacher", messages=M, tools=TOOLS, temperature=.7, top_p=.8, max_tokens=4000, seed=seed + turn)
            except Exception as e:
                if "400" in str(e)[:40] or "context" in str(e): end = "context"; break
                raise
            m = r.choices[0].message; pt += r.usage.prompt_tokens; ct += r.usage.completion_tokens; tc = m.tool_calls or []
            M.append({"role": "assistant", "content": m.content or "", **({"tool_calls": [{"id": x.id, "type": "function", "function": {"name": x.function.name, "arguments": x.function.arguments}} for x in tc]} if tc else {})})
            if not tc:
                # the model sometimes announces a step without taking it: ask it to go on (at most 3 times)
                if nudge < 3 and turn < TURNS and (not R.edits or (m.content or "").rstrip().endswith((":", "..."))): nudge += 1; M.append({"role": "user", "content": "The change is not finished. Continue by calling a tool."}); continue
                end = "length" if r.choices[0].finish_reason == "length" else "done"; break
            for x in tc:
                try: a = json.loads(x.function.arguments or "{}"); assert isinstance(a, dict)
                except Exception: a = None
                o = await go(R.call, x.function.name, a) if a is not None else "error: arguments are not valid JSON"; calls[x.function.name] += 1
                if R.edits and first is None: first = turn
                M.append({"role": "tool", "tool_call_id": x.id, "content": clip(o, 14000)})
            if r.usage.total_tokens > CTX: end = "context"; break
        pkg = await go(R.package); g = await go(grade, c, f, pkg)
        base = {p: s for p, s in src.items()}; ch = {p: s for p, s in pkg.items() if base.get(p) != s}
        return dict(cb=c["id"], task=f["id"], ver=ver, k=k, **g, end=end, turns=turn, pt=pt, ct=ct, first_edit=first, nudge=nudge, calls=dict(calls), read=R.read, edits=R.edits, sec=round(time.time() - t0), changed=ch, msgs=M[2:])
    finally: B.rmdir(R.d)
async def main():
    from concurrent.futures import ThreadPoolExecutor
    from big.chat import client
    C = json.load(open(sys.argv[1])); out, n = sys.argv[2], int(sys.argv[3]); vers = sys.argv[4].split(",") if len(sys.argv) > 4 else ["orig"]; I, m = os.environ.get("SHARD", "0/1").split("/"); I = {int(x) for x in I.split(",")}; m = int(m); k0 = int(os.environ.get("K0", 0)); conc = int(os.environ.get("CONC", 12))
    J = [(c, f, v, k) for c in C for f in c["feats"] for v in vers for k in range(k0, k0 + n) if v == "orig" or v in c.get("versions", {})]; random.Random(0).shuffle(J); J = [j for q, j in enumerate(J) if q % m in I]
    done = set()
    if os.path.exists(out):
        for l in open(out):
            try: r = json.loads(l); done.add((r["task"], r["ver"], r["k"]))
            except Exception: pass
    J = [j for j in J if (j[1]["id"], j[2], j[3]) not in done]; cl = client(); sem = asyncio.Semaphore(conc); ex = ThreadPoolExecutor(conc + 4); t0 = time.time(); st = collections.Counter(); [B.depdir(c) for c in {j[0]["id"]: j[0] for j in J}.values()]
    print("START", len(J), "runs,", len(done), "already done", flush=True)
    with open(out, "a") as fo:
        async def one(c, f, v, k):
            async with sem:
                try: r = await solve(cl, c, f, v, c["src"] if v == "orig" else c["versions"][v], k, ex)
                except Exception as e: st["error"] += 1; print("ERR", f["id"], repr(e)[:200], flush=True); return
            fo.write(json.dumps(r) + "\n"); fo.flush(); st["n"] += 1; st["ok"] += r["ok"]; st["ct"] += r["ct"]; st["turns"] += r["turns"]; st[r["end"]] += 1
            if st["n"] % 20 == 0 or st["n"] == len(J): dt = time.time() - t0; print(f"{st['n']}/{len(J)} {dt:.0f}s {3600*st['n']/dt:.0f} runs/h pass {st['ok']/st['n']:.2f} tok/run {st['ct']/st['n']:.0f} turns {st['turns']/st['n']:.1f} {st['ct']/dt:.0f} tok/s", {k: st[k] for k in ("done", "turns", "context", "length", "error")}, flush=True)
        await asyncio.gather(*[one(*j) for j in J])
    print("AGENT_DONE", dict(st), round(time.time() - t0), "s")
if __name__ == "__main__": asyncio.run(main())
