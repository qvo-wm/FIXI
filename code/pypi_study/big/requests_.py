"""Step 2b. Write a change request for each removed feature, audit that the hidden tests check nothing unstated, revise once, drop unsupported tests.
python requests_.py TASKS.json OUT.json"""
import sys, os, json, re, asyncio, collections, time; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from big.chat import client
WRITE = """A Python package called `{pkg}` is about to gain this feature. Below are a reference implementation and tests that nobody else will see.

REFERENCE ({what}):
```python
{code}
```

TESTS:
```python
{tests}
```

Write the change request that a user of the package would file to ask for this feature. Someone who has the package but sees neither the reference nor the tests must be able to implement it and pass the tests.
- {where}
- Give the exact name, signature, parameter names, defaults and return type.
- State all behaviour the tests rely on: results, formats, edge cases, exact error types, and exact message texts if a test checks them.
- Describe only what can be seen from outside. Never mention file names, module paths, private helpers, how to implement it, the tests, or that a reference exists.
- At most 250 words, plain prose or short bullets. Small usage examples are fine, but do not copy test inputs wholesale.
Reply with the request only."""
FIX = "\n\nAn earlier draft was:\n{old}\n\nA reader could not derive these points from it. State them clearly this time:\n{missing}"
AUDIT = """A developer gets this change request for the Python package `{pkg}` and can read the package's code, but not the tests.

REQUEST:
{req}

HIDDEN TESTS:
```python
{tests}
```

For each test function, decide whether everything it checks about the NEW feature is stated in the request or is the only reasonable reading of it. Behaviour of already existing parts of the package does not need to be stated. Reply with one line per test function and nothing else:
<test function name>: OK
or
<test function name>: MISSING <what is not stated>
Test functions: {names}"""
def key(t): return t.split("::", 1)[1].split("[")[0]
def only(hid, ids):  # test source shown to the model
    return "\n\n".join(hid[p] for p in sorted(hid))[:14000]
async def main():
    C = json.load(open(sys.argv[1])); cl = client(); sem = asyncio.Semaphore(24); st = collections.Counter(); t0 = time.time()
    async def ask(p, temp, seed):
        async with sem: r = await cl.chat.completions.create(model="teacher", messages=[{"role": "user", "content": p}], temperature=temp, max_tokens=1500, seed=seed); return r.choices[0].message.content.strip()
    async def one(c, f):
        tests = only(f["hidden"], f["hidden_ids"]); names = sorted({key(t).split("::")[-1] for t in f["hidden_ids"]}); fn = f["kind"] != "method"
        w = dict(pkg=c["name"], code=f["code"][:9000], tests=tests, what=f["kind"] + (f" of class {f['cls']}" if f["cls"] else ""),
                 where=f"Say that `{f['name']}` must be importable directly from the top-level package: `from {c['name']} import {f['name']}`." if fn else f"Say that it is a {'property or method' if '@property' in f['code'][:200] else 'method'} of the existing class `{f['cls']}`.")
        stems = {p.split("/")[-1][:-3] for p in c["src"]} - {"__init__", c["name"], f["name"]}; miss = ""; req = None
        for rnd in range(3):
            req = await ask(WRITE.format(**w) + (FIX.format(old=req, missing=miss) if miss else ""), .3, rnd)
            leak = [h for h in f["helpers"] if h in req] + re.findall(r"\b[\w/]+\.py\b", req) + [m for m in re.findall(r"\b%s\.([a-z_]\w*)" % re.escape(c["name"]), req) if m in stems] + [x for x in ("reference impl", "hidden test", "the tests") if x in req.lower()]
            a = await ask(AUDIT.format(pkg=c["name"], req=req, tests=tests, names=", ".join(names)), 0, 0); v = dict(re.findall(r"^\W*(\w+)\W*:\s*\W*(OK|MISSING.*)$", a, re.M)); bad = {n: v.get(n, "MISSING no verdict") for n in names if not v.get(n, "").startswith("OK")}
            f.setdefault("log", []).append(dict(req=req, bad=bad, leak=leak))
            if not bad and not leak: break
            miss = "\n".join(f"- {x[8:]}" for x in bad.values()) + ("\n- Do not mention: " + ", ".join(leak) if leak else "")
        st["round%d" % rnd] += 1
        # the audit above only improves the wording; tests are dropped later, on evidence from real solutions (calib.py)
        clean = [x for x in f["log"] if not x["leak"]]
        if not clean: st["leak"] += 1; return None
        b = min(clean, key=lambda x: len(x["bad"])); f["request"] = b["req"]; st["fully_clear"] += not b["bad"]; return f
    out = []
    R = await asyncio.gather(*[asyncio.gather(*[one(c, f) for f in c["feats"]]) for c in C])
    for c, fs in zip(C, R):
        c["feats"] = [f for f in fs if f]
        if len(c["feats"]) >= 3: out.append(c)
        else: st["package_dropped"] += 1
    json.dump(out, open(sys.argv[2], "w")); print("REQUESTS", len(out), "packages", sum(len(c["feats"]) for c in out), "tasks", dict(st), round(time.time() - t0), "s")
if __name__ == "__main__": asyncio.run(main())
