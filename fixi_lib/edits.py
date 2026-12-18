"""Parse and apply model edits. Formats: sr (search/replace), defs (changed definitions, AST-merged), whole (full files)."""
import ast, re, textwrap

class EditError(Exception): pass
FENCE = re.compile(r"```[a-zA-Z]*[ \t]*\n(.*?)\n?```", re.S)
SR = re.compile(r"<{5,}\s*SEARCH[^\n]*\n(.*?)\n?={5,}[ \t]*\n(.*?)\n?>{5,}\s*REPLACE", re.S)
FILEHDR = re.compile(r"^[ \t]*(?:#+[ \t]*)?(?:\*\*)?FILE:[ \t]*`?([^\s`*]+)`?", re.M)

def _file_for(text, pos, files):
    if len(files) == 1: return next(iter(files))
    hs = [m for m in FILEHDR.finditer(text) if m.start() <= pos]
    if not hs or hs[-1].group(1) not in files: raise EditError("no_file_header")
    return hs[-1].group(1)

def _replace(src, a, b):
    if not a.strip():
        return src.rstrip("\n") + "\n\n" + b + "\n"
    if src.count(a) == 1: return src.replace(a, b)
    if src.count(a) > 1: raise EditError("search_ambiguous")
    # tolerant: compare stripped-right lines, then allow one uniform indentation shift
    S, A = src.split("\n"), [l.rstrip() for l in a.strip("\n").split("\n")]
    for dedent in (False, True):
        norm = (lambda ls: textwrap.dedent("\n".join(ls)).split("\n")) if dedent else (lambda ls: ls)
        hits = [i for i in range(len(S) - len(A) + 1) if norm([l.rstrip() for l in S[i:i+len(A)]]) == norm(A)]
        if len(hits) == 1:
            i = hits[0]; B = b.strip("\n").split("\n")
            if dedent:
                ind = lambda ls: min((len(l) - len(l.lstrip()) for l in ls if l.strip()), default=0)
                d = ind(S[i:i+len(A)]) - ind(A)
                B = [(" " * d + l if d > 0 else l[-d:]) if l.strip() else l for l in B]
            return "\n".join(S[:i] + B + S[i+len(A):])
        if len(hits) > 1: raise EditError("search_ambiguous")
    raise EditError("search_not_found")

def apply_sr(files, text):
    out = dict(files); ms = list(SR.finditer(text))
    if not ms: raise EditError("no_blocks")
    for m in ms:
        f = _file_for(text, m.start(), files); out[f] = _replace(out[f], m.group(1), m.group(2))
    return _check(out)

def _span(n):
    return min([n.lineno] + [d.lineno for d in getattr(n, "decorator_list", [])]) - 1, n.end_lineno

def _names(n):
    if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)): return {n.name}
    if isinstance(n, ast.Assign): return {t.id for t in n.targets if isinstance(t, ast.Name)}
    if isinstance(n, ast.AnnAssign) and isinstance(n.target, ast.Name): return {n.target.id}
    return set()

def _key(n):
    """Property getter/setter pairs share a name, so the decorator suffix is part of the key."""
    s = ""
    for d in getattr(n, "decorator_list", []):
        if isinstance(d, ast.Attribute) and d.attr in ("setter", "deleter", "getter"): s = d.attr
    return frozenset(_names(n)), s

def _merge_body(src, old_body, new_src, new_body, indent, end):
    """Return list of (start, end, replacement_lines) edits against src lines."""
    NL = new_src.split("\n"); edits = []; idx = {_key(n): n for n in old_body if _names(n)}
    for n in new_body:
        a, b = _span(n); seg = NL[a:b]
        if isinstance(n, (ast.Import, ast.ImportFrom)):
            if ast.dump(n) not in {ast.dump(o) for o in old_body}: edits.append(("import", seg))
            continue
        if isinstance(n, ast.Expr): continue               # docstrings / usage lines
        k = _key(n)
        if not k[0]: continue
        o = idx.get(k)
        if o is None: edits.append((end, end, [""] + seg))
        elif isinstance(n, ast.ClassDef) and isinstance(o, ast.ClassDef):
            edits += _merge_body(src, o.body, new_src, n.body, indent + 4, o.end_lineno)
        else: edits.append((*_span(o), seg))
    return edits

def apply_defs(files, text):
    blocks = [(m.start(), m.group(1)) for m in FENCE.finditer(text)]
    if not blocks: raise EditError("no_blocks")
    out = dict(files)
    for pos, code in blocks:
        f = _file_for(text, pos, files); src = out[f]
        code = re.sub(r"^\s*#\s*FILE:.*\n", "", code)
        try: new, old = ast.parse(code), ast.parse(src)
        except SyntaxError: raise EditError("syntax")
        L = src.split("\n"); ed = _merge_body(src, old.body, code, new.body, 0, len(L))
        imps = [e[1] for e in ed if e[0] == "import"]; ed = [e for e in ed if e[0] != "import"]
        for a, b, seg in sorted(ed, key=lambda e: -e[0]): L[a:b] = seg
        if imps:
            at = 0
            for n in old.body:
                if isinstance(n, ast.ImportFrom) and n.module == "__future__" or (n is old.body[0] and isinstance(n, ast.Expr)): at = n.end_lineno
            # insertion point precedes every definition edit, so line numbers there are unchanged
            L[at:at] = [l for s in imps for l in s]
        if not ed and not imps: raise EditError("empty_edit")
        out[f] = "\n".join(L)
    return _check(out)

def apply_whole(files, text):
    blocks = [(m.start(), m.group(1)) for m in FENCE.finditer(text)]
    if not blocks: raise EditError("no_blocks")
    out = dict(files)
    if len(files) == 1: out[next(iter(files))] = max((b for _, b in blocks), key=len) + "\n"
    else:
        for pos, code in blocks: out[_file_for(text, pos, files)] = code + "\n"
    return _check(out)

def _check(out):
    for s in out.values():
        try: ast.parse(s)
        except (SyntaxError, ValueError): raise EditError("syntax")
    return out

APPLY = {"sr": apply_sr, "defs": apply_defs, "whole": apply_whole}

def show(files):
    return "\n\n".join(f"FILE: {p}\n```python\n{s.rstrip()}\n```" for p, s in files.items())
