import pytest
from fixi_lib.edits import *
F = {"m.py": 'import re\n\nX = 1\n\ndef f(a):\n    return a\n\nclass C:\n    def g(self):\n        return 1\n\n    @property\n    def p(self):\n        return 2\n\n    @p.setter\n    def p(self, v):\n        pass\n'}
def sr(a, b): return f"<<<<<<< SEARCH\n{a}\n=======\n{b}\n>>>>>>> REPLACE"
def ev(files):
    ns = {}; exec(files["m.py"], ns); return ns
def test_sr_exact(): assert ev(apply_sr(F, sr("    return a", "    return a+1")))["f"](1) == 2
def test_sr_indent_shift(): assert ev(apply_sr(F, sr("def g(self):\n    return 1", "def g(self):\n    return 9")))["C"]().g() == 9
def test_sr_missing():
    with pytest.raises(EditError, match="not_found"): apply_sr(F, sr("nope", "x"))
def test_sr_ambiguous():
    with pytest.raises(EditError, match="ambiguous"): apply_sr({"m.py": "a=1\nb=2\na=1\n"}, sr("a=1", "a=3"))
def test_sr_syntax():
    with pytest.raises(EditError, match="syntax"): apply_sr(F, sr("    return a", "    return ("))
def test_defs():
    n = ev(apply_defs(F, "```python\nimport math\nX = 5\ndef f(a):\n    return math.floor(a)\ndef h():\n    return X\nclass C:\n    def g(self):\n        return 7\n    def k(self):\n        return 8\n```"))
    c = n["C"](); assert (n["f"](1.5), n["h"](), c.g(), c.k(), c.p) == (1, 5, 7, 8, 2)
    c.p = 3
def test_defs_setter_kept_separate():
    s = apply_defs(F, "```python\nclass C:\n    @property\n    def p(self):\n        return 4\n```")["m.py"]; assert "p.setter" in s and "return 4" in s and "return 2" not in s
def test_defs_future_import():
    G = {"m.py": '"""doc"""\nfrom __future__ import annotations\ndef f():\n    return 1\n'}
    assert ev(apply_defs(G, "```python\nimport math\ndef f():\n    return math.pi\n```"))["f"]() > 3
def test_whole(): assert ev(apply_whole(F, "hi\n```python\ndef z(): return 3\n```"))["z"]() == 3
def test_multi_file():
    G = {"a/x.py": "v=1\n", "a/y.py": "v=1\n"}; o = apply_sr(G, "FILE: a/y.py\n" + sr("v=1", "v=2")); assert o == {"a/x.py": "v=1\n", "a/y.py": "v=2\n"}
    with pytest.raises(EditError, match="header"): apply_sr(G, sr("v=1", "v=2"))
from fixi_lib.mech import *
def test_mech():
    s = {"m.py": '"""d"""\ndef f(a, b=2):\n    """doc"""\n    total = a  # c\n    for item in range(b):\n        total += item\n    k = 3\n    g = lambda q: q + k\n    try:\n        zed = 1 / a\n    except ZeroDivisionError as err:\n        zed = str(err)\n    return total, g(1), zed\n'}
    a, b, c = ev(s)["f"], ev(stripped(s))["f"], ev(formatting_only(s))["f"]
    assert a(3) == b(3) == c(3) and a(0) == b(0) and "total" not in stripped(s)["m.py"] and "doc" not in stripped(s)["m.py"] and "lambda q: q + k" in stripped(s)["m.py"]
