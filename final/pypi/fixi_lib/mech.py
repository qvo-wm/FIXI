"""Deterministic, behaviour-preserving transforms used as controls (no model involved)."""
import ast, builtins, keyword

def formatting_only(files):
    """Comments and docstrings kept as they are in the AST; layout normalised."""
    return {p: ast.unparse(ast.parse(s)) + "\n" for p, s in files.items()}

class _Strip(ast.NodeTransformer):
    def _b(self, n):
        self.generic_visit(n)
        if n.body and isinstance(n.body[0], ast.Expr) and isinstance(n.body[0].value, ast.Constant) and isinstance(n.body[0].value.value, str): n.body = n.body[1:] or [ast.Pass()]
        return n
    visit_FunctionDef = visit_ClassDef = visit_Module = _b

class _Locals(ast.NodeTransformer):
    """Rename local variables (not parameters, globals, or anything touched by nested scopes) to v0, v1..."""
    def visit_FunctionDef(self, f):
        nested = [n for b in f.body for n in ast.walk(b) if isinstance(n, (ast.FunctionDef, ast.Lambda, ast.ClassDef, ast.Global, ast.Nonlocal, ast.ListComp, ast.SetComp, ast.DictComp, ast.GeneratorExp))]
        hold = {a.arg for a in ast.walk(f) if isinstance(a, ast.arg)} | {x.id for n in nested for x in ast.walk(n) if isinstance(x, ast.Name)}
        for n in nested:
            if isinstance(n, (ast.Global, ast.Nonlocal)): hold |= set(n.names)
            if isinstance(n, (ast.FunctionDef, ast.ClassDef)): hold.add(n.name)
        bad = {n.name for b in f.body for n in ast.walk(b) if isinstance(n, ast.ExceptHandler) and n.name} | {a.asname or a.name for b in f.body for n in ast.walk(b) if isinstance(n, (ast.Import, ast.ImportFrom)) for a in n.names}
        uses = any(isinstance(n, ast.Name) and n.id in ("locals", "vars") for n in ast.walk(f)) or any(isinstance(n, ast.Match) for n in ast.walk(f))
        loc = sorted({n.id for b in f.body for n in ast.walk(b) if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Store)} - hold - bad)
        if not uses:
            mp = {v: f"v{i}" for i, v in enumerate(loc)}
            for b in f.body:
                for n in ast.walk(b):
                    if isinstance(n, ast.Name) and n.id in mp: n.id = mp[n.id]
        for b in f.body: self.visit(b)
        return f

def stripped(files):
    """Remove comments and docstrings and make local names meaningless."""
    out = {}
    for p, s in files.items():
        t = _Locals().visit(_Strip().visit(ast.parse(s))); out[p] = ast.unparse(ast.fix_missing_locations(t)) + "\n"
    return out
