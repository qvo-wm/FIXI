"""Shared helpers for the FIXI pipeline: paths, prompts, code cleaning, and a sandboxed runner."""
import ast
import json
import os
import re
import resource
import subprocess
import sys
import tempfile
import time

# Paths (set by ../config.sh; the defaults work without it)
#   FIXI_HOME      working folder; each run reads and writes FIXI_HOME/data[_<run>]/
#   FIXI_RUNS_DIR  where LoRA checkpoints go (large; put it on a local disk)
#   FIXI_RUN       which run: "" = pilot, "large" = main run, "heldout" = held-out programs
HOME = os.path.expanduser(os.environ.get("FIXI_HOME", "~/fixi"))
RUN = os.environ.get("FIXI_RUN", "")
DATA = os.path.join(HOME, f"data_{RUN}" if RUN else "data")
RUNS = os.path.join(os.path.expanduser(os.environ.get("FIXI_RUNS_DIR", os.path.join(HOME, "runs"))), RUN)
os.makedirs(DATA, exist_ok=True)

# Programs under test always run with the same Python 3.11 interpreter (the training env, FIXI_TEST_PY),
# whichever env launched the script, so run times are comparable across steps.
PY = os.environ.get("FIXI_TEST_PY") or next(
    (p for p in (os.path.expanduser("~/.conda/envs/fixi/bin/python"),) if os.path.exists(p)), sys.executable)

# ---------------------------------------------------------------- jsonl helpers
def read_jsonl(path):
    if not os.path.exists(path):
        return []
    with open(path) as f:
        return [json.loads(l) for l in f if l.strip()]


def append_jsonl(path, rows):
    with open(path, "a") as f:
        for r in rows:
            f.write(json.dumps(r) + "\n")


# ---------------------------------------------------------------- prompts
# The 4 rewrite styles used to create candidate variants (generator = Qwen2.5-Coder-14B-Instruct).
STYLES = {
    "names": "Rename variables and functions to short, descriptive names. Do not change the logic or the structure.",
    "control": "Simplify the control flow: reduce nesting, use early continue/break/return, remove redundant branches and flags. Keep the algorithm the same.",
    "helper": "Split the program into small, well-named helper functions, one per step, with a main() function called at the end.",
    "combined": "Rewrite the program so that a language model could read and predict it as easily as possible: clear names, flat and simple control flow, and small functions where they help.",
}

GEN_TEMPLATE = (
    "Here is a correct Python 3 solution to a programming problem.\n\n"
    "Problem:\n{statement}\n\n"
    "Program:\n```python\n{code}\n```\n\n"
    "Task: {instruction}\n"
    "Rules: the new program must read the same input from stdin and print exactly the same output. "
    "Keep the same time complexity. Do not import new modules. Do not add comments or docstrings. "
    "Return only the complete program in one ```python code block."
)

# The prompt the trained rewriter (FIXI) sees: same as in the training guide.
FIXI_PROMPT = (
    "Rewrite this Python program so it is easier for a language model to understand. "
    "Keep the exact input/output behaviour. Return only the code.\n\n"
    "Problem:\n{statement}\n\nProgram:\n```python\n{code}\n```"
)

STATEMENT_CHARS = 3000


def extract_code(text):
    """Return the last ```python block (or the whole text if none)."""
    blocks = re.findall(r"```(?:python|py)?\s*\n(.*?)```", text, re.S)
    if blocks:
        return max(blocks, key=len).strip("\n")
    return text.strip()


# ---------------------------------------------------------------- cleaning (same rules as the LM-CC repo)
def remove_comments_and_docstrings(code):
    """Copied from xchen121/lm-cc scripts/utils/utils.py so scores match the paper."""
    string_placeholders = []
    string_pattern = r'''(
        \"\"\" (?:\\. | "(?!\"\"") | [^\\"])*? \"\"\" |
        \''' (?:\\. | '(?!'') | [^\\'])*? \'''     |
        " (?: \\. | [^"\\] )* "                    |
        ' (?: \\. | [^'\\] )* '
    )'''

    def replace_string(match):
        string_placeholders.append(match.group(1))
        return f"__STRING_{len(string_placeholders)-1}__"

    code = re.sub(string_pattern, replace_string, code, flags=re.DOTALL | re.VERBOSE)
    code = re.sub(r"#.*", "", code)
    for idx, content in enumerate(string_placeholders):
        code = code.replace(f"__STRING_{idx}__", content)
    code = re.sub(r'^(?:\s*)(["\']{3}.*?["\']{3})(?:\s*)$', "", code, flags=re.DOTALL | re.MULTILINE)
    patterns = [
        r'(def\s+\w+\(.*?\):\s*?\n)(\s*["\']{3}.*?["\']{3}\n)',
        r'(class\s+\w+.*?:\s*?\n)(\s*["\']{3}.*?["\']{3}\n)',
        r'(async\s+def\s+\w+\(.*?\):\s*?\n)(\s*["\']{3}.*?["\']{3}\n)',
    ]
    for pattern in patterns:
        code = re.sub(pattern, r"\1", code, flags=re.DOTALL)
    lines = [line for line in code.splitlines() if line.strip()]
    return "\n".join(lines)


def black_format(code):
    import black
    try:
        return black.format_str(code, mode=black.Mode())
    except Exception:
        return None


def clean(code):
    """Program text used everywhere (running, scoring, training): no comments/docstrings, black-formatted.
    Returns None if it does not parse."""
    try:
        code = remove_comments_and_docstrings(code)
        ast.parse(code)
    except Exception:
        return None
    return black_format(code)


def lmcc_input(code):
    """What the LM-CC scorer reads: the repo's format_python_code also drops decorator lines."""
    if "@" in code:
        code = "\n".join(l for l in code.split("\n") if not l.strip().startswith("@"))
    return black_format(code) or code


# ---------------------------------------------------------------- imports
SAFE_MODULES = {
    "sys", "math", "collections", "itertools", "functools", "heapq", "bisect", "string", "re",
    "operator", "fractions", "decimal", "copy", "array", "typing", "statistics", "io", "random",
    "cmath", "numbers", "dataclasses", "enum",
}


def top_imports(code):
    mods = set()
    for node in ast.walk(ast.parse(code)):
        if isinstance(node, ast.Import):
            mods |= {a.name.split(".")[0] for a in node.names}
        elif isinstance(node, ast.ImportFrom) and node.module:
            mods.add(node.module.split(".")[0])
    return mods


# ---------------------------------------------------------------- sandboxed runner
def _limits(cpu_s):
    def f():
        resource.setrlimit(resource.RLIMIT_AS, (4 << 30, 4 << 30))
        resource.setrlimit(resource.RLIMIT_CPU, (int(cpu_s) + 1, int(cpu_s) + 1))
        resource.setrlimit(resource.RLIMIT_FSIZE, (16 << 20, 16 << 20))
        resource.setrlimit(resource.RLIMIT_NPROC, (64, 64))
        os.setsid()
    return f


def run_program(code, stdin, timeout):
    """Run code on stdin. Returns (status, stdout, seconds). status: ok | error | timeout."""
    with tempfile.TemporaryDirectory(dir="/tmp") as d:
        path = os.path.join(d, "main.py")
        with open(path, "w") as f:
            f.write(code)
        t0 = time.perf_counter()
        try:
            p = subprocess.run(
                [PY, "-I", path], input=stdin.encode(), capture_output=True, timeout=timeout,
                cwd=d, preexec_fn=_limits(timeout), env={"PATH": "/usr/bin:/bin", "PYTHONHASHSEED": "0"},
            )
        except subprocess.TimeoutExpired:
            return "timeout", "", timeout
        dt = time.perf_counter() - t0
        if p.returncode != 0:
            return "error", p.stderr.decode(errors="replace")[-300:], dt
        return "ok", p.stdout.decode(errors="replace"), dt


def same_output(a, b):
    """Token-wise comparison (whitespace-insensitive), as most CodeContests checkers do."""
    return a.split() == b.split()
