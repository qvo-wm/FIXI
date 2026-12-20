import ast
from big.cut import Pkg, Tests, strip
SRC = {"p/__init__.py": '"""P."""\nfrom .a import f, g\nfrom .b import C\n\n__all__ = ["f", "g", "C"]\n',
"p/a.py": "import re\nimport math\n\ndef _h(x):\n    return re.sub('a', 'b', x)\n\n\ndef f(x):\n    " + "\n    ".join(["y = x"] * 8) + "\n    return _h(y)\n\n\ndef g(x):\n    return math.floor(x)\n",
"p/b.py": "class C:\n    def keep(self):\n        return 1\n\n    def m(self, k):\n        " + "\n        ".join(["k += 1"] * 8) + "\n        return k\n"}
TST = {"tests/test_a.py": "from p.a import f, g\nfrom p import C\n\ndef test_f1():\n    assert f('a') == 'b'\n\ndef test_f2():\n    assert f('c') == 'c'\n\ndef test_g():\n    assert g(1.5) == 1\n\nclass TestC:\n    def test_m(self):\n        assert C().m(1) == 9\n"}
ids = {"tests/test_a.py::test_f1": ["p/a.py|f|8", "p/a.py|_h|4"], "tests/test_a.py::test_f2": ["p/a.py|f|8"], "tests/test_a.py::test_g": ["p/a.py|g|20"], "tests/test_a.py::TestC::test_m": ["p/b.py|C.m|5"]}
c = dict(top="p", name="p", src=sorted(SRC), tests=sorted(TST), files={**SRC, **TST}); c["pass"] = ids; c["imp"] = []
def run(files, code):
    import sys, types, tempfile, os, subprocess
    d = tempfile.mkdtemp()
    for p, s in files.items(): os.makedirs(os.path.dirname(f"{d}/{p}"), exist_ok=True); open(f"{d}/{p}", "w").write(s)
    return subprocess.run([sys.executable, "-c", code], cwd=d, capture_output=True, text=True)
def test_features():
    F = {f["q"]: f for f in Pkg(c).features()}
    assert set(F) == {"f", "C.m", "C"} and [h[1] for h in F["f"]["helpers"]] == ["_h"]
def test_without():
    P = Pkg(c); F = {f["q"]: f for f in P.features()}; S = P.without([F["f"], F["C.m"]])
    assert "_h" not in S["p/a.py"] and "import re" not in S["p/a.py"] and "import math" in S["p/a.py"] and '"f"' not in S["p/__init__.py"] and "def m" not in S["p/b.py"]
    assert run(S, "import p; assert p.g(1.5)==1; assert not hasattr(p,'f'); assert p.__all__==['g','C']").returncode == 0
    assert run(P.without([F["C.m"]], F["f"]), "import p; assert p.f('a')=='b'").returncode == 0
def test_tests():
    T = Tests(c); v = T.keep([("tests/test_a.py", "test_g")], {"f"})["tests/test_a.py"]
    assert "test_f1" not in v and "import g" in v and "test_m" not in v; ast.parse(v)
    h = T.keep([("tests/test_a.py", "test_f1")], set(), "f")["tests/test_a.py"]
    assert h.startswith("from p import f\n") and "from p.a import g" in h and "test_g" not in h
def test_all_multiline():
    s = strip('__all__ = [\n    "a",\n    "b",\n    "c",\n]\n', (), {"b"}, {"b"}); assert ast.literal_eval(s.split("=")[1].strip()) == ["a", "c"]
def test_empty_block():
    s = strip("try:\n    from x import a\nexcept ImportError:\n    a = None\nclass K:\n    def z(self):\n        return 1\n", {6}, {"a"}); ast.parse(s); assert s.count("pass") == 2
