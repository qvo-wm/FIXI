from fixi_lib.check import *
def test_consensus():
    o = [{"a": "int:1", "b": "int:1", "c": "EXC:NameError", "d": "EXC:ValueError"}] * 3 + [{"a": "int:2", "b": "int:2", "c": "int:1", "d": "EXC:ValueError"}] * 2
    assert consensus(o) == {"a": "int:1", "b": "int:1", "d": "EXC:ValueError"}
    assert "a" not in consensus(o[:2] + o[3:])          # 2 v 2 is not agreement
def test_private_dropped():
    pre, f = split_functions("import m\ndef probe_1(): return m._x\ndef probe_2(): return m.x\ndef probe_3(): return m.C().__len__()", "probe", "probe_"); assert len(f) == 2
def test_informative():
    b = {}; assert not informative({str(i): "EXC:TypeError" for i in range(8)}, b) and not informative({str(i): "bool:True" for i in range(8)}, b)
    w = {str(i): f"int:{i}" for i in range(4)}; assert informative(w, b) and not informative(w, w)
