HERE = os.path.dirname(os.path.abspath(__file__))
def load(d):
    return {os.path.relpath(os.path.join(r, f), d).replace(os.sep, "/"): open(os.path.join(r, f), encoding="utf-8").read() for r, _, fs in os.walk(d) for f in fs if f.endswith(".py")} if os.path.isdir(d) else {}
def plain(files): return {p: ast.unparse(ast.fix_missing_locations(_Strip().visit(ast.parse(s)))) for p, s in files.items()}
def behaviour(files, scripts):
    out = {}
    for i, s in enumerate(scripts):
        w = tempfile.mkdtemp()
        try:
            for p, t in files.items(): q = os.path.join(w, "pkg", p); os.makedirs(os.path.dirname(q), exist_ok=True); open(q, "w", encoding="utf-8").write(t)
            json.dump({"script": s}, open(os.path.join(w, "in.json"), "w")); open(os.path.join(w, "runner.py"), "w").write(RUNNER)
            try: p = subprocess.run([sys.executable, "-s", os.path.join(w, "runner.py"), "probes", w], cwd=w, stdin=subprocess.DEVNULL, capture_output=True, timeout=20, env={**os.environ, "PYTHONHASHSEED": "0"})
            except subprocess.TimeoutExpired: out[f"set {i + 1}"] = "took too long"; continue
            k = p.stdout.rfind(b"\n@@"); r = json.loads(p.stdout[k + 3:]) if k >= 0 else {"ok": False, "err": p.stderr[-300:].decode(errors="replace"), "res": {}}
            if not r["ok"]: out[f"set {i + 1}"] = "could not run: " + r["err"]
            out.update({f"set {i + 1}, {a}": b for a, b in r["res"].items()})
        finally: shutil.rmtree(w, ignore_errors=True)
    return out
def check(name):
    """(status, size change in %, reason)"""
    old, new = load(f"{HERE}/input/{name}"), load(f"{HERE}/output/{name}")
    if not new: return "TODO", None, ""
    if set(old) != set(new): return "FAIL", None, f"files differ: missing {sorted(set(old) - set(new))}, extra {sorted(set(new) - set(old))}"
    try: a, b = plain(old), plain(new)
    except SyntaxError as e: return "FAIL", None, f"syntax error: {e}"
    size = 100 * (sum(map(len, b.values())) / sum(map(len, a.values())) - 1)
    if all(ast.dump(ast.parse(old[p])) == ast.dump(ast.parse(new[p])) for p in old): return "SAME", 0.0, ""
    x, y = interface(old), interface(new); bad = [k for k in x if y.get(k) != x[k]]
    if bad: return "FAIL", size, "public name removed or its parameters changed: " + ", ".join(bad[:5])
    if not keeps_docs(old, new): return "FAIL", size, "a public docstring or type hint was removed or reworded"
    scripts = json.load(open(f"{HERE}/checks/{name}.json")); x, again, y = behaviour(old, scripts), behaviour(old, scripts), behaviour(new, scripts)
    bad = [k for k in x if x[k] == again.get(k) != y.get(k)] + [k for k in y if k not in x]      # only checks that are repeatable on the original
    if bad:
        k = bad[0]; i, _, fn = k.partition(", "); src = next((ast.unparse(n) for n in ast.parse(scripts[int(i[4:]) - 1]).body if getattr(n, "name", "") == fn), "")
        return "FAIL", size, f"{len(bad)} behaviour check(s) differ. First: {k}\n{src}\n  original: {str(x.get(k))[:300]}\n  rewrite:  {str(y.get(k))[:300]}"
    return "OK", size, ""
if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if a != "--pack"]; names = args or sorted(os.listdir(f"{HERE}/input")); rows = []
    for n in names:
        if not os.path.isdir(f"{HERE}/input/{n}"): sys.exit(f"no codebase called {n}")
        s, z, why = check(n); rows.append((n, s, z, why)); print(f"{s:5s} {n:34s}" + (f" size {z:+.1f}%" if z is not None else "") + (f"  {why}" if why else ""), flush=True)
    print(", ".join(f"{sum(r[1] == s for r in rows)} {s}" for s in ("OK", "SAME", "FAIL", "TODO")))
    if "--pack" in sys.argv:
        with zipfile.ZipFile(f"{HERE}/results.zip", "w", zipfile.ZIP_DEFLATED) as z:
            for n in names:
                for p, t in load(f"{HERE}/output/{n}").items(): z.writestr(f"output/{n}/{p}", t)
            z.writestr("report.txt", "\n".join(f"{n}\t{s}\t{'' if x is None else round(x, 1)}\t{w.splitlines()[0] if w else ''}" for n, s, x, w in rows) + "\n")
        print("wrote results.zip")
