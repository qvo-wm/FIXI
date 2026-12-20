"""Pipeline parts that need no GPU or sandbox: config, data loading, split, external rewrites, step bookkeeping."""
import os, json, zipfile, pytest
from pipeline import config as CF, data as DA

def cfg_file(tmp_path, data, extra=""):
    p = tmp_path / "run.toml"; p.write_text(f"[data]\n{data}\n[run]\nworkdir = \"out\"\n{extra}"); return str(p)

def test_defaults_and_paths(tmp_path):
    c = CF.load(cfg_file(tmp_path, 'codebases = "code"'))
    assert c["data"]["codebases"] == [str(tmp_path / "code")] and c["run"]["workdir"] == str(tmp_path / "out") and c["train"]["beta"] == 0.1 and c["rewrite"]["tries"] == 4

def test_unknown_setting_and_empty_data(tmp_path):
    with pytest.raises(KeyError): CF.load(cfg_file(tmp_path, 'codebases = ["x"]\ntypo = 1'))
    with pytest.raises(ValueError): CF.load(cfg_file(tmp_path, ''))

def test_example_configs_load():
    for f in ("configs/example.toml", "configs/proposal_dec2026.toml"): c = CF.load(f); assert c["data"]["codebases"]
    assert len(CF.load("configs/proposal_dec2026.toml")["rewrite"]["extra"]) == 8

def test_folder_jsonl_json(tmp_path):
    d = tmp_path / "code"; (d / "pkg" / "pkg").mkdir(parents=True); (d / "pkg" / "pkg" / "__init__.py").write_text("x = 1\n"); (d / "pkg" / "tests").mkdir()
    (d / "pkg" / "tests" / "test_a.py").write_text("assert 1\n"); (d / "single.py").write_text("def f():\n    return 2\n"); (d / "broken.py").write_text("def (:\n")
    (tmp_path / "a.jsonl").write_text(json.dumps({"files": {"m.py": "y = 2\n"}}) + "\n"); (tmp_path / "b.json").write_text(json.dumps([{"id": "pkg", "files": {"z.py": "z = 3\n"}}, {"id": "big", "files": {"b.py": "a = 1\n" * 500}}]))
    c = CF.load(cfg_file(tmp_path, 'codebases = ["code", "a.jsonl", "b.json"]')); R, rep = DA.load(c); ids = [r["id"] for r in R]
    assert ids[:2] == ["pkg", "single"] and len(ids) == 3 and R[0]["files"] == {"pkg/__init__.py": "x = 1\n"}
    assert "'duplicate id': 1" in rep[0] and "'does not parse': 1" in rep[0] and "'too long': 1" in rep[0]

def test_split(tmp_path):
    c = CF.load(cfg_file(tmp_path, 'codebases = ["x"]\ntest = 0.2\nval = 2')); ids = [f"c{i}" for i in range(10)]; S = DA.split(c, ids)
    assert (len(S["test"]), len(S["val"]), len(S["train"])) == (2, 2, 6) and DA.split(c, ids[::-1]) == S and sorted(sum(S.values(), [])) == sorted(ids)
    (tmp_path / "s.json").write_text(json.dumps({"train": ["c1", "zz"], "test": ["c2"]})); c2 = CF.load(cfg_file(tmp_path, 'codebases = ["x"]\nsplit_file = "s.json"'))
    assert DA.split(c2, ["c1", "c2"]) == {"train": ["c1"], "val": [], "test": ["c2"]}
    with pytest.raises(ValueError): DA.split(c, ids[:3])

def test_read_extra(tmp_path):
    z = tmp_path / "r.zip"
    with zipfile.ZipFile(z, "w") as f: f.writestr("results/output/01_x/x/a.py", "a = 1\n"); f.writestr("results/report.txt", "")
    (tmp_path / "ids.json").write_text(json.dumps({"01_x": "cb1"}))
    assert DA.read_extra(str(z), str(tmp_path / "ids.json")) == {"cb1": {"x/a.py": "a = 1\n"}} and DA.read_extra(str(z)) == {"01_x": {"x/a.py": "a = 1\n"}}

def test_steps_bookkeeping(tmp_path):
    from pipeline import run as RN
    c = CF.load("configs/proposal_dec2026.toml"); assert RN.sources(c) == ["proposal", "lmcc"] + [f"extra{k}" for k in range(1, 9)]
    assert RN.methods(c) == ["readable", "lmcc_prompt", "sft", "sft_dpo", "sft_ext"] and "useful_qwen2.5-coder-7b-instruct.json" in RN.outputs(c, "useful")
    assert list(RN.STEPS) == ["prepare", "rewrite", "score", "pairs", "train", "generate", "check", "tasks", "useful", "report"]
