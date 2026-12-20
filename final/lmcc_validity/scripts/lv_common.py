"""Shared helpers for the LM-CC validity study: paths, sandboxed execution, renaming transforms, answer parsing."""
import ast
import builtins
import json
import keyword
import os
import random
import re
import shutil
import subprocess
import tempfile

WORK = os.environ.get("LV_WORK", "/scratch/qvo/lmcc_validity/work")
CC_DATA = os.environ.get("LV_CC_DATA", "/scratch/qvo/fixi/cc")          # the CodeContests study (teammate's data)
CRUX = os.environ.get("LV_CRUX", "/scratch/qvo/lmcc_validity/data/cruxeval/test.jsonl")
# programs under test run with the CodeContests study's Python 3.11 (same as its checker)
TEST_PY = os.environ.get("LV_TEST_PY", "/scratch/qvo/fixi/cc/envs/fixi/bin/python")
os.makedirs(WORK, exist_ok=True)


def read_jsonl(path):
    if not os.path.exists(path):
        return []
    with open(path) as f:
        return [json.loads(l) for l in f if l.strip()]


def write_jsonl(path, rows, mode="w"):
    with open(path, mode) as f:
        for r in rows:
            f.write(json.dumps(r) + "\n")


# ---------------------------------------------------------------- sandbox (bubblewrap: no network, no home, read-only system)
def _pyroot():
    real = os.path.realpath(TEST_PY)
    return os.path.dirname(os.path.dirname(real)), real   # interpreter prefix, real binary


def run_sandboxed(code, stdin="", timeout=5.0, main_script=None):
    """Run `code` saved as /w/main.py. If main_script is given it is run instead (it may import main).
    Returns (status, stdout_or_error, seconds); status in ok | error | timeout."""
    import time
    w = tempfile.mkdtemp(dir="/dev/shm", prefix="lv_")
    try:
        open(os.path.join(w, "main.py"), "w").write(code)
        entry = "/w/main.py"
        if main_script is not None:
            open(os.path.join(w, "run.py"), "w").write("import sys\nsys.path.insert(0, '/w')\n" + main_script); entry = "/w/run.py"
        prefix, real = _pyroot()
        ro = [x for d in ("/usr", "/lib", "/lib64", "/bin", "/etc/alternatives") if os.path.exists(d) for x in ("--ro-bind", d, d)]
        venv = os.path.dirname(os.path.dirname(TEST_PY))
        cmd = ["prlimit", f"--as={4 << 30}", f"--cpu={int(timeout) + 1}", f"--fsize={16 << 20}", "--nproc=256",
               "bwrap", "--unshare-all", "--die-with-parent", "--new-session", "--clearenv", *ro,
               "--ro-bind", prefix, prefix, "--ro-bind", venv, venv, "--ro-bind", w, "/w", "--tmpfs", "/tmp", "--proc", "/proc",
               "--dev", "/dev", "--chdir", "/w", "--setenv", "PYTHONHASHSEED", "0", "--setenv", "HOME", "/tmp",
               "--setenv", "LANG", "C.UTF-8", real, "-I", "-S", entry]
        t0 = time.perf_counter()
        try:
            p = subprocess.run(cmd, input=stdin.encode(), capture_output=True, timeout=timeout + 2)
        except subprocess.TimeoutExpired:
            return "timeout", "", timeout
        dt = time.perf_counter() - t0
        if p.returncode != 0:
            err = p.stderr.decode(errors="replace")[-300:]
            return ("timeout" if p.returncode in (-9, 137, 152, -24) and dt >= timeout else "error"), err, dt
        return "ok", p.stdout.decode(errors="replace"), dt
    finally:
        shutil.rmtree(w, ignore_errors=True)


def same_output(a, b):
    """Whitespace-insensitive comparison, as CodeContests checkers (and the teammate's code) do."""
    return a.split() == b.split()


# ---------------------------------------------------------------- formatting
def black_format(code):
    import black
    try:
        return black.format_str(code, mode=black.Mode())
    except Exception:
        return None


def normalise(code):
    """ast round trip + black: the formatting every version of a program shares, so renaming is the only change."""
    try:
        return black_format(ast.unparse(ast.parse(code)))
    except Exception:
        return None


# ---------------------------------------------------------------- renaming
RESERVED = set(dir(builtins)) | set(keyword.kwlist) | {"self", "cls", "f", "main", "_"}


def bound_names(tree):
    """Names the program itself binds (variables, parameters, local functions), excluding module imports and dunders."""
    names, imported, attr_or_kw = set(), set(), set()
    for n in ast.walk(tree):
        if isinstance(n, ast.Name) and isinstance(n.ctx, (ast.Store, ast.Del)):
            names.add(n.id)
        elif isinstance(n, ast.arg):
            names.add(n.arg)
        elif isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            names.add(n.name)
        elif isinstance(n, ast.ExceptHandler) and n.name:
            names.add(n.name)
        elif isinstance(n, (ast.Import, ast.ImportFrom)):
            imported |= {(a.asname or a.name).split(".")[0] for a in n.names}
        elif isinstance(n, ast.keyword) and n.arg:
            attr_or_kw.add(n.arg)
        elif isinstance(n, ast.Attribute):
            attr_or_kw.add(n.attr)
    # a name used as a keyword argument or attribute could refer to it by string: leave those alone
    return {x for x in names if x not in RESERVED and x not in imported and x not in attr_or_kw and not x.startswith("__")}


class _Renamer(ast.NodeTransformer):
    def __init__(self, m):
        self.m = m

    def visit_Name(self, n):
        n.id = self.m.get(n.id, n.id); return n

    def visit_arg(self, n):
        n.arg = self.m.get(n.arg, n.arg); return n

    def _def(self, n):
        n.name = self.m.get(n.name, n.name); self.generic_visit(n); return n
    visit_FunctionDef = visit_AsyncFunctionDef = visit_ClassDef = _def

    def visit_ExceptHandler(self, n):
        if n.name:
            n.name = self.m.get(n.name, n.name)
        self.generic_visit(n); return n

    def visit_Global(self, n):
        n.names = [self.m.get(x, x) for x in n.names]; return n
    visit_Nonlocal = visit_Global


def _short_names():
    import itertools
    for k in itertools.count(1):
        for t in itertools.product("abcdefghijklmnopqrstuvwxyz", repeat=k):
            yield "".join(t)


def rename(code, scheme, seed=0):
    """scheme: 'short' (a, b, c, ...) or 'random' (meaningless 4-6 letter names). Returns black-formatted code or None."""
    try:
        tree = ast.parse(code)
    except SyntaxError:
        return None
    targets = sorted(bound_names(tree))
    if not targets:
        return None
    used = {n.id for n in ast.walk(tree) if isinstance(n, ast.Name)} | RESERVED
    rng = random.Random(f"{seed}:{code}")
    m, gen = {}, _short_names()
    for t in targets:
        while True:
            new = next(gen) if scheme == "short" else "".join(rng.choice("bcdfghjklmnpqrstvwxz") for _ in range(rng.randint(4, 6)))
            if new not in used and new not in m.values() and not keyword.iskeyword(new):
                break
        m[t] = new
    if all(k == v for k, v in m.items()):
        return None
    return black_format(ast.unparse(_Renamer(m).visit(tree)))


# ---------------------------------------------------------------- answers
def split_thinking(text):
    """-> (reasoning, answer part). Works for '<think>...</think>answer' and for templates that put <think> in the prompt."""
    if "</think>" in text:
        a, b = text.split("</think>", 1)
        return a.replace("<think>", ""), b
    return "", text


def extract_code(text):
    blocks = re.findall(r"```(?:python|py)?\s*\n(.*?)```", text, re.S)
    return max(blocks, key=len).strip("\n") if blocks else None


def crux_answer(text):
    m = re.findall(r"\[ANSWER\](.*?)\[/ANSWER\]", text, re.S)
    if not m:
        return None
    a = m[-1].strip()
    a = re.sub(r"^```(?:python)?\s*|\s*```$", "", a).strip()
    if "==" in a:                          # 'assert f(...) == X' style
        a = a.split("==", 1)[1].strip()
    return a


def crux_correct(pred, gold):
    if pred is None:
        return False
    try:
        return ast.literal_eval(pred) == ast.literal_eval(gold)
    except Exception:
        return pred.strip() == gold.strip()


def cc_answer(text):
    blocks = re.findall(r"```[a-zA-Z]*\n(.*?)```", text, re.S)
    return blocks[-1] if blocks else None
