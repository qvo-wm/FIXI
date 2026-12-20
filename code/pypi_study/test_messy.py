import sys, subprocess, tempfile, os
from big.messy import transform, movable, fits
SRC = {"p/__init__.py": "from .a import f\nfrom .sub.b import C\n", "p/a.py": "from __future__ import annotations\nimport math\n_K = 2\ndef _help(x: int) -> int:\n    'doc'\n    # c\n    total = x * _K\n    return total\ndef f(x: int) -> int:\n    return _help(math.floor(x))\n",
 "p/sub/__init__.py": "", "p/sub/b.py": "from __future__ import annotations\nfrom ..a import f\nimport math\nclass C:\n    def __init__(self, v):\n        self._v = v\n    def go(self):\n        return f(self._v) + math.ceil(0.5)\n"}
def check(files, code):
    d = tempfile.mkdtemp()
    for p, s in files.items(): os.makedirs(os.path.dirname(f"{d}/{p}"), exist_ok=True); open(f"{d}/{p}", "w").write(s)
    r = subprocess.run([sys.executable, "-c", code], cwd=d, capture_output=True, text=True); assert r.returncode == 0, r.stderr
USE = "import p, p.a, p.sub.b; from p.sub import b; assert p.f(2.5)==4 and p.C(3).go()==7 and b.C is p.C and p.a.f is p.f"
def test_all():
    import ast
    M = movable({p: ast.parse(s) for p, s in SRC.items()}, "p"); assert set(M) == {"p/a.py", "p/sub/b.py"} and fits(M, ["p/a.py"], "p/sub/b.py"); G = [["p/a.py", "p/sub/b.py"]]
    for g in ([], G, [["p/a.py"], ["p/sub/b.py"]]):
        s = transform(SRC, "p", ["docs", "locals", "names", "hints"], set(), g); t = "\n".join(s.values()); check(s, USE); assert "_help" not in t and "total" not in t and "doc" not in t and "int" not in t
def test_frozen():
    t = "\n".join(transform(SRC, "p", ["names"], {"_v"}).values()); assert "_v" in t and "_K" not in t
