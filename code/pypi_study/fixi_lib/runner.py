"""Runs INSIDE the sandbox: python runner.py MODE. Reads /w/in.json, prints one JSON line. MODE: probes | tests"""
import sys, json, io, contextlib, resource
_t = int(sys.argv[2])
for _r, _v in ((resource.RLIMIT_CPU, _t), (resource.RLIMIT_AS, 1_500_000_000), (resource.RLIMIT_FSIZE, 20_000_000), (resource.RLIMIT_NPROC, 32), (resource.RLIMIT_CORE, 0)):
    resource.setrlimit(_r, (_v, _v))
sys.path.insert(0, "/w/pkg"); sys.dont_write_bytecode = True
job = json.load(open("/w/in.json")); mode = sys.argv[1]
real_out = sys.stdout

def canon(v, d=0):
    if d > 8: raise ValueError("deep")
    if v is None or isinstance(v, (bool, int, str, bytes, complex)): 
        return type(v).__name__ + ":" + (repr(v) if type(v) in (bool, int, str, bytes, complex, type(None)) else str(v))
    if isinstance(v, float): return "float:" + repr(round(v, 9))
    if isinstance(v, (set, frozenset)): return "set{" + ",".join(sorted(canon(x, d+1) for x in v)) + "}"
    if isinstance(v, dict): return "dict{" + ",".join(canon(k, d+1) + "=" + canon(x, d+1) for k, x in v.items()) + "}"
    if isinstance(v, (list, tuple)): return ("list[" if isinstance(v, list) else "tuple(") + ",".join(canon(x, d+1) for x in v) + "]"
    r = repr(v)
    if " at 0x" in r or "object at" in r: raise ValueError("opaque")
    return type(v).__name__ + ":" + r

lines = set(); pk = "/w/pkg/"
def tracer(f, e, a):
    fn = f.f_code.co_filename
    if not fn.startswith(pk): return None
    if e == "line": lines.add((fn[len(pk):], f.f_lineno))
    return tracer

res = {}; ns = {"__name__": "checks"}
try:
    if job.get("cov"): sys.settrace(tracer)
    with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
        exec(compile(job["script"], "checks.py", "exec"), ns)
        pre = "probe" if mode == "probes" else "test"
        for k in [k for k in list(ns) if k.startswith(pre) and callable(ns[k])]:
            try:
                v = ns[k]()
                res[k] = canon(v)[:4000] if mode == "probes" else "PASS"
            except (KeyboardInterrupt, SystemExit, MemoryError): res[k] = "ABORT"
            except ValueError as e:
                res[k] = "OPAQUE" if str(e) in ("opaque", "deep") else "EXC:ValueError"
            except BaseException as e: res[k] = "EXC:" + type(e).__name__
    out = {"ok": True, "res": res}
except BaseException as e: out = {"ok": False, "err": type(e).__name__ + ": " + str(e)[:200], "res": res}
sys.settrace(None)
if job.get("cov"): out["lines"] = sorted(lines)
real_out.write("\n@@" + json.dumps(out) + "\n"); real_out.flush()
