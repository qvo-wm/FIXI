"""Training examples for the rewriter, from every version that passed the checks. Rules fixed before training:
- score = LM-CC on the code without comments and docstrings; a gap counts when it is more than GAP of the higher score
- SFT, as proposed: original -> each valid version that scores lower than the original
- SFT, extended: any version -> the lowest-scoring version, when the gap counts
- DPO, as proposed: for the original as input, a lower-scoring version is preferred over a higher-scoring one (the unchanged original is a possible output), when the gap counts; at most CAP pairs per codebase, largest gaps first
python prop/data.py OUT.json VERSIONS.json:SCORES.json ..."""
import sys, os, json, ast, collections; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from fixi_lib.edits import show
GAP, CAP = 0.05, 10
BAD = {("ubiquerg", "control#0", "trial_aim")}     # passed every check but changes behaviour (found by reading)
INSTR = "Rewrite this Python code so that it is easier for a language model to read, without changing its behaviour. Keep every public name, docstring, comment and type hint."
def prompt(files): return f"{INSTR}\n\n{show(files)}\n\nReply with the complete rewritten code" + (" in one Python code block." if len(files) == 1 else ", one Python code block per file, each preceded by a line 'FILE: <path>'.")
def answer(files): return show(files) if len(files) > 1 else f"```python\n{next(iter(files.values())).rstrip()}\n```"
def norm(files): return tuple(sorted((p, ast.dump(ast.parse(s))) for p, s in files.items()))
def collect_items(items, exclude=()):
    """items: (versions {id: {key: files}}, scores {id: {key: {"lmcc"}}}, source name). exclude: (id, key, source) of versions found wrong by hand.
    -> {id: {normalised code: (score, files, label)}}, identical code counted once"""
    V = collections.defaultdict(dict); exclude = {tuple(x) for x in exclude}
    for Vs, Ss, src in items:
        for c, vs in Vs.items():
            for k, f in vs.items():
                if k in Ss.get(c, {}) and (c, k, src) not in exclude: V[c].setdefault(norm(f), (Ss[c][k]["lmcc"], f, "orig" if k == "orig" else f"{src}:{k}"))
    return V
def collect(specs, names):
    """December 2026 command line: VERSIONS.json:SCORES.json specs; BAD names the project, not the id"""
    items = []
    for spec in specs:
        vf, sf = spec.split(":"); items.append((json.load(open(vf)), json.load(open(sf)), os.path.basename(sf).removeprefix("scores_code_").rsplit(".", 2)[0]))
    ids = {p: c for c, p in names.items()}; return collect_items(items, [(ids.get(p), k, s) for p, k, s in BAD])
def build(V, gap=GAP, cap=CAP):
    GAP, CAP = gap, cap
    out = dict(sft=[], sft_ext=[], dpo=[]); st = collections.Counter()
    for c, vs in V.items():
        X = sorted(vs.values(), key=lambda x: x[0]); o = next(x for x in X if x[2] == "orig"); best = X[0]
        out["sft"] += [dict(cb=c, prompt=prompt(o[1]), answer=answer(f), gain=1 - s / o[0], src=k) for s, f, k in X if s < o[0]]
        out["sft_ext"] += [dict(cb=c, prompt=prompt(f), answer=answer(best[1]), gain=1 - best[0] / s, src=k) for s, f, k in X[1:] if best[0] < (1 - GAP) * s][:CAP]
        P = sorted(((h[0] - l[0], l, h) for i, l in enumerate(X) for h in X[i + 1:] if l[0] < (1 - GAP) * h[0]), key=lambda z: -z[0])[:CAP]
        out["dpo"] += [dict(cb=c, prompt=prompt(o[1]), chosen=answer(l[1]), rejected=answer(h[1]), gap=1 - l[0] / h[0]) for _, l, h in P]
        st["codebases"] += 1; st["have a lower version"] += best[2] != "orig"
    return out, st
if __name__ == "__main__":
    names = {c["id"]: c["project"] for f in ("trial", "rest") for c in json.load(open(f"{os.path.dirname(sys.argv[1])}/{f}.json"))}
    D, st = build(collect(sys.argv[2:], names)); json.dump(D, open(sys.argv[1], "w")); print(dict(st), {k: (len(v), len({d["cb"] for d in v})) for k, v in D.items()})
