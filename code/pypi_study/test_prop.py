import ast
from prop.rewrite import interface, STYLE, ask
from prop.score import controls
A = {"m.py": 'X = 1\n\n# note\ndef f(a, b=2):\n    """doc\n\n    more"""\n\n    return a + b\nclass C:\n    def go(self, *, k=None): return k\n    def _h(self): pass\n'}
def test_interface():
    o = interface(A); assert set(o) == {"m.py:X", "m.py:f", "m.py:C", "m.py:C.go"}
    n = interface({"m.py": A["m.py"].replace("def f(a, b=2)", "def f(a: int, b: int = 2) -> int").replace("_h", "_helper")}); assert n == o
    for x, y in (("b=2", "c=2"), ("b=2", "b"), ("def go", "def gone"), ("X = 1", "_X = 1")): assert any(interface({"m.py": A["m.py"].replace(x, y)}).get(k) != v for k, v in o.items())
def test_controls():
    c = controls(A); t = ast.dump(ast.parse(A["m.py"])); assert ast.dump(ast.parse(c["c_blanklines"]["m.py"])) == t and ast.dump(ast.parse(c["c_nocomments"]["m.py"])) == t
    assert "# note" in c["c_blanklines"]["m.py"] and "# note" not in c["c_nocomments"]["m.py"] and '"""' in c["c_nocomments"]["m.py"] and "doc" not in c["c_nodocs"]["m.py"]
def test_prompts():
    for s in STYLE: p = ask(A, s); assert "def f(a, b=2)" in p and "LM-CC" not in p and "Behaviour must stay" in p
def test_keeps_docs():
    from prop.rewrite import keeps_docs
    B = {"m.py": '"""Mod."""\ndef f(a: int, b=2) -> int:\n    """Add two numbers together."""\n    # note\n    t = a + b\n    return t\ndef _g(x: int): return x\n'}; r = lambda *q: {"m.py": B["m.py"].replace(*q)}
    assert keeps_docs(B, r("    t = a + b\n    return t", "    return a + b")) and keeps_docs(B, r("x: int", "x"))
    for q in (("a: int", "a"), (" -> int", ""), ('    """Add two numbers together."""\n', ""), ('"""Mod."""\n', ""), ("Add two numbers together.", "Sum.")): assert not keeps_docs(B, r(*q)), q
def test_aim_prompt():
    from prop.rewrite import FOCUS
    for s in FOCUS: assert "Keep every existing docstring" in ask(A, s, True) and "surprising token" not in ask(A, s, False)
def test_parse():
    from prop.rewrite import parse
    code = 'X = """\n```python\nhi\n```\n"""\nY = 1'; F = {"a.py": "X = 1\n"}
    for t in (code.replace("```", "~~~"), f"```python\n{code}\n```", f"Here you go:\n```python\n{code}\n```\nDone."): assert "Y = 1" in parse(F, t)["a.py"]
    assert parse({"a.py": "", "b.py": "b = 1\n"}, "**FILE: a.py**\n```python\na = 2\n```") == {"a.py": "a = 2\n", "b.py": "b = 1\n"}
def test_kit_checker_compiles():
    from prop.make_kit import checker
    s = checker(); compile(s, "check.py", "exec"); assert "/w/" not in s and "resource" not in s and "def keeps_docs" in s
def test_pairs():
    from prop.data import build
    f = lambda s: {"a.py": f"x = {s}\n"}
    D, st = build({"c": {1: (100, f(1), "orig"), 2: (90, f(2), "q:a"), 3: (97, f(3), "q:b"), 4: (120, f(4), "q:c")}})
    assert [d["src"] for d in D["sft"]] == ["q:a", "q:b"] and len(D["sft_ext"]) == 3 and all("x = 2" in d["answer"] for d in D["sft_ext"])
    n = lambda t: int(t.split("x = ")[1][0]); assert {(n(d["chosen"]), n(d["rejected"])) for d in D["dpo"]} == {(2, 4), (2, 1), (2, 3), (1, 4), (3, 4)} and st["have a lower version"] == 1   # 2 vs 3: 90 < 0.95 * 97
def test_trained_format_parses():
    from prop.data import prompt, answer
    from prop.rewrite import parse
    for f in ({"a.py": "x = 1\n"}, {"p/a.py": "x = 1\n", "p/b.py": "y = 2\n"}):
        assert parse(f, answer(f)) == f and "FILE: " in prompt(f)
def test_infer_prompts():
    from prop.infer import ask
    f = {"a.py": "x = 1\n"}; assert len({ask(m, f) for m in ("readable", "lmcc_prompt", "trained")}) == 3
def test_mutate():
    from prop.tasks import mutate, sites
    import ast; s = "def f(a, b):\n    return a < b and a + 1\n"; n = len(list(sites(ast.parse(s))))
    M = {mutate(s, k) for k in range(n)}; assert n == 4 and len(M) == 4 and all(m != ast.unparse(ast.parse(s)) + "\n" for m in M)
def test_literal():
    from prop.useful import literal
    assert literal("```python\n[1, 'a']\n```") == "[1, 'a']" and literal("x = 1") is None and literal("{'a': (1, 2)}") == "{'a': (1, 2)}"
def test_report(capsys):
    from prop.report import rq1, rq2
    S = {"a": {"orig": {"lmcc": 100}, "sft": {"lmcc": 90}}, "b": {"orig": {"lmcc": 100}}}; W = {"sft": {"a": "ok", "b": "cut off"}}
    rq1(S, W); o = capsys.readouterr().out; assert "1/2" in o and "-5.0%" in o
    rq2([dict(kind="predict", cb="a", version=v, task=0, res=r) for v, r in (("orig", ["pass", "wrong"]), ("sft", ["pass", "pass"]))], "x"); assert "+50.0" in capsys.readouterr().out
