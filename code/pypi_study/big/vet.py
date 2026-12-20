"""Step 1b. Run each package's own tests 3 times in the sandbox; keep tests that always pass, with the functions each one executes.
python vet.py IN.jsonl OUT.jsonl WORKERS"""
import sys, os, json, collections, time; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from concurrent.futures import ProcessPoolExecutor, as_completed
from fixi_lib import box as B
def vet(l):
    c = json.loads(l); d = B.newdir(); t0 = time.time()
    try:
        B.write(c["files"], d); dep = B.depdir(c); T = [t for t in c["tests"] if not t.endswith("conftest.py") and not t.endswith("__init__.py")]
        a = B.pytest(d, c["top"], T, 90, 0, True, dep=dep); ok = {k for k, v in a["rec"].items() if v.get("o") == "passed"}
        if len(ok) < 40: return "few_pass", c["project"], len(ok), (collections.Counter(a.get("errs") or [a["tail"]]).most_common(1)[0][0]), None
        for s in (1, 2): r = B.pytest(d, c["top"], T, 90, s, dep=dep); ok &= {k for k, v in r["rec"].items() if v.get("o") == "passed"}
        if len(ok) < 40: return "unstable", c["project"], len(ok), r["tail"], None
        c["pass"] = {k: ["|".join(map(str, f)) for f in a["rec"][k].get("fn", [])] for k in sorted(ok)}; c["imp"] = ["|".join(map(str, f)) for f in a["imp"]]; c["sec"] = round((time.time() - t0) / 3, 1)
        return "ok", c["project"], len(ok), "", c
    except Exception as e: return "err", c["project"], 0, repr(e)[:300], None
    finally: B.rmdir(d)
if __name__ == "__main__":
    L = open(sys.argv[1]).read().splitlines(); L = L[slice(*map(int, sys.argv[4].split(":")))] if len(sys.argv) > 4 else L; st = collections.Counter(); t0 = time.time(); bad = []; done = set()
    if os.path.exists(sys.argv[2]): done = {json.loads(l)["id"] for l in open(sys.argv[2]) if l.endswith("\n")}; L = [l for l in L if json.loads(l)["id"] not in done]; print("resuming after", len(done), flush=True)
    with open(sys.argv[2], "a") as f, ProcessPoolExecutor(int(sys.argv[3])) as ex:
        for q in as_completed([ex.submit(vet, l) for l in L]):
            s, p, n, tail, c = q.result(); st[s] += 1
            if c: f.write(json.dumps(c) + "\n"); f.flush()
            else: bad.append((s, p, n, tail.strip().splitlines()[-1][:120] if tail.strip() else ""))
    print("VETTED", len(L), dict(st), round(time.time() - t0), "s"); [print("  ", *b) for b in bad]
