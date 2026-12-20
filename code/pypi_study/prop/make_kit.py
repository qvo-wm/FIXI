"""Build a self-contained zip that a chat model with file access can work through by itself.  python prop/make_kit.py SET.json KITNAME [START COUNT]"""
import sys, os, json, inspect, zipfile; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from prop import rewrite as R; from fixi_lib import mech as M
H = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(H)
def runner():
    s = open(f"{ROOT}/fixi_lib/runner.py").read(); a = s.index("_t = int("); b = s.index('sys.path.insert(0, "/w/pkg")')
    return (s[s.index("import sys"):a] + "W = sys.argv[2]\n" + s[b:]).replace("import sys, json, io, contextlib, resource", "import sys, json, io, contextlib").replace('"/w/pkg"', 'W + "/pkg"').replace('"/w/in.json"', 'W + "/in.json"').replace('"/w/pkg/"', 'W + "/pkg/"')
def checker():
    """check.py uses the very same rule functions as our own pipeline."""
    return '"""Compares each rewrite in output/ with its original in input/.  python check.py [NAME ...] [--pack]"""\nimport ast, json, os, shutil, subprocess, sys, tempfile, zipfile\n\nRUNNER = ' + repr(runner()) + "\n\n" + "\n".join(inspect.getsource(f) for f in (R.interface, R.documented, R.keeps_docs, M._Strip)) + open(f"{H}/kit/check_main.py").read()
def build(C, name, out):
    C = sorted(C, key=lambda c: sum(map(len, c["files"].values()))); ids = {f"{i:02d}_{c['project']}": c["id"] for i, c in enumerate(C, 1)}; os.makedirs(out, exist_ok=True)
    with zipfile.ZipFile(f"{out}/{name}.zip", "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr(f"{name}/README.md", open(f"{H}/kit/README.md").read().replace("@N@", str(len(C)))); z.writestr(f"{name}/check.py", checker()); z.writestr(f"{name}/output/.keep", "")
        for (n, _), c in zip(ids.items(), C):
            for p, s in c["files"].items(): z.writestr(f"{name}/input/{n}/{p}", s)
            z.writestr(f"{name}/checks/{n}.json", json.dumps(c["probe_scripts"]))
    json.dump(ids, open(f"{out}/{name}.ids.json", "w"), indent=1); return ids
if __name__ == "__main__":
    C = json.load(open(sys.argv[1])); a, n = (int(x) for x in sys.argv[3:5]) if len(sys.argv) > 4 else (0, len(C)); print(len(build(C[a:a + n], sys.argv[2], f"{ROOT}/chatgpt")), f"codebases in chatgpt/{sys.argv[2]}.zip")
