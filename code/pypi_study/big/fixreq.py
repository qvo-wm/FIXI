"""Step 2d. Correct each request against the reference, remove mentions of tests or internals, and add the exact signature.
python fixreq.py FINAL.json OUT.json      env SHARD=i/n"""
import sys, os, json, re, ast, asyncio, collections, textwrap; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from big.chat import client
from big.requests_ import only
P = """Below is a change request for the Python package `{pkg}`, followed by the reference code and tests that only you can see.

REQUEST:
{req}

REFERENCE:
```python
{code}
```

TESTS:
```python
{tests}
```

Correct the request:
- Fix every statement or example that contradicts the reference or the tests, and remove contradictions inside the request.
- Add any externally visible behaviour the tests rely on that is missing (results, formats, error types, exact messages).
- Remove every mention of tests, hidden or internal code, file names, private helpers, and vague phrases such as "works as expected".
- Keep everything else. At most 320 words.
Reply with the corrected request only."""
BAN = re.compile(r"\b(hidden|tests?|test suite|reference implementation|inferred)\b|\b[\w/]+\.py\b", re.I)
def signature(f):
    n = ast.parse(textwrap.dedent(f["code"])).body if f["kind"] != "method" else ast.parse("class _X:\n" + textwrap.indent(textwrap.dedent(f["code"]), "    ")).body[0].body
    d = next(x for x in n if getattr(x, "name", "") == f["name"]); head = lambda q, nm: f"{nm}({ast.unparse(q.args)})" + (f" -> {ast.unparse(q.returns)}" if q.returns else "")
    if isinstance(d, ast.ClassDef):
        b = [ast.unparse(x) for x in d.bases if not ast.unparse(x).startswith("_")]; i = next((x for x in d.body if getattr(x, "name", "") == "__init__"), None)
        return (f"class {f['name']}({', '.join(b)})" if b else f"class {f['name']}") + (", constructor " + head(i, f["name"]).replace("(self, ", "(").replace("(self)", "()").replace(" -> None", "") if i else "")
    dec = [ast.unparse(x) for x in d.decorator_list if ast.unparse(x) in ("staticmethod", "classmethod", "property")]; return (f"{dec[0]} " if dec else "") + head(d, f["name"])
async def main():
    i, m = map(int, os.environ.get("SHARD", "0/1").split("/")); C = json.load(open(sys.argv[1]))[i::m]; cl = client(); sem = asyncio.Semaphore(16); st = collections.Counter()
    async def one(c, f):
        try: sig = signature(f)
        except Exception as e: sig = None; st["no_sig"] += 1
        best = None
        for s in range(3):
            async with sem: r = await cl.chat.completions.create(model="teacher", messages=[{"role": "user", "content": P.format(pkg=c["name"], req=f["request"], code=f["code"][:9000], tests=only(f["hidden"], f["hidden_ids"])) + ("\nDo not use the words test, hidden or inferred." if s else "")}], temperature=.2, max_tokens=1500, seed=s)
            t = r.choices[0].message.content.strip()
            if not BAN.search(t) and not any(h in t for h in f["helpers"]): best = t; break
        if best is None:                          # last resort: drop the offending lines
            best = "\n".join(l for l in t.splitlines() if not BAN.search(l) and not any(h in l for h in f["helpers"])); st["lines_cut"] += 1
        where = f"It must be importable as `from {c['name']} import {f['name']}`." if f["kind"] != "method" else f"It belongs to the existing class `{f['cls']}`."
        f["request_v1"], f["request"] = f["request"], best + (f"\n\nExact signature: `{sig}`. {where}" if sig else "\n\n" + where); st["ok"] += 1
    await asyncio.gather(*[one(c, f) for c in C for f in c["feats"]]); json.dump(C, open(sys.argv[2], "w")); print("FIXREQ", dict(st))
if __name__ == "__main__": asyncio.run(main())
