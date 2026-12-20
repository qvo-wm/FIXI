from .edits import show
PROBES = """Here is a small Python codebase.

{code}

Write 25 probe functions that record its current behaviour through its PUBLIC interface only, so that someone could later detect any accidental behaviour change. Rules:
- Start with the needed imports from the codebase ({mods}).
- Each probe is named probe_1, probe_2, ... takes no arguments, calls the code with concrete inputs, and RETURNS plain built-in values (numbers, strings, lists, tuples, dicts, sets, booleans, None). Convert custom objects to built-ins through public attributes or methods.
- Never touch names that start with an underscore. No assertions, printing, files, network, time or randomness.
- Together they must exercise every public function and method and as many branches as possible, including edge cases and inputs that raise errors (just let the exception escape).
Reply with one Python code block and nothing else."""

TASKS = """Here is a small Python codebase.

{code}

You maintain it. Write {n} different future change requests that real users might file, each with check functions. Rules for each request:
- It asks for new or changed behaviour that the code does NOT have today, and that needs understanding of how existing parts work together. Avoid trivial wrappers and one-line changes. Spread requests over different parts of the code.
- It is precise and self-contained: give exact names and signatures of any new public function, method or parameter, defaults, return values, error types and edge cases. Someone who sees only the request and the code must arrive at exactly the same observable results as anyone else who implements it correctly.
- It describes only externally visible behaviour. Never mention private names, internal structure or how to implement it. Existing behaviour must otherwise stay unchanged.
- Checks: 6 to 8 functions named probe_1, probe_2, ... that take no arguments, call the code as it should work AFTER the change with concrete inputs, and RETURN plain built-in values (convert objects through public attributes or methods). Return the full resulting value (the whole string, list or dict), never just a membership test, length or True/False comparison. Do NOT compute or assert expected results. Construct every object correctly, exactly as the existing code requires. Cover the main behaviour, defaults, interaction with existing features, and the edge cases and errors the request states (let exceptions escape). Use only public names, importing from the codebase ({mods}). No files, network, time or randomness.

Use exactly this layout for every request:
### REQUEST
<text>
### CHECKS
```python
<code>
```"""

FMT = {
"sr": """Reply with one or more edit blocks and nothing else:
{hdr}<<<<<<< SEARCH
<exact existing lines, copied character for character, unique in the file>
=======
<replacement lines>
>>>>>>> REPLACE
Keep each block small. To add new code, search for a nearby existing line and repeat it in the replacement.""",
"defs": """Reply with one Python code block{perfile} containing only the top-level definitions you add or change, each written out in full. To change or add methods, write the class statement with only the changed or new methods inside it; all other methods are kept automatically. Include any new imports. Do not repeat unchanged definitions and do not use placeholders such as '...'.""",
"whole": """Reply with the complete updated file in one Python code block{perfile}. Do not omit anything.""",
}
def fmt(kind, files):
    multi = len(files) > 1
    return FMT[kind].format(hdr="FILE: <path>\n" if multi else "", perfile=" per changed file, preceded by a line 'FILE: <path>'," if multi else "") if kind != "sr" else FMT["sr"].replace("{hdr}", "FILE: <path>\n" if multi else "")

SOLVE = """Here is a small Python codebase.

{code}

Make this change:
{request}

Keep all other behaviour unchanged. {fmt}"""

def mods(files):
    return ", ".join(sorted({p[:-3].replace("/", ".").removesuffix(".__init__") for p in files}))
def probes(files): return PROBES.format(code=show(files), mods=mods(files))
def tasks(files, n, avoid=()):
    s = TASKS.format(code=show(files), mods=mods(files), n=n)
    return s + ("\n\nThese were already requested. Ask for clearly different things:\n" + "\n".join("- " + a for a in avoid) if avoid else "")
def solve(files, request, kind): return SOLVE.format(code=show(files), request=request, fmt=fmt(kind, files))

# Rewriting styles. The rewriter never sees the future tasks.
STYLES = {
"readable": "Refactor it to be as readable as possible for a human maintainer.",
"llm_edit": "Refactor it so that another language model, seeing this code for the first time, can correctly add features and change behaviour with small local edits.",
"decompose": "Split long or deeply nested functions into small single-purpose helpers with clear inputs and outputs, and remove duplicated logic.",
"names_docs": "Do not change the structure. Improve private and local names, add accurate type hints, and add short docstrings and comments that state behaviour, invariants and edge cases.",
"explicit": "Make control flow and data flow explicit: early returns instead of nesting, no clever one-liners, no hidden mutation, named constants, and one obvious place for each rule.",
}
BAD = {
"tangled": "Make it as hard as possible to understand and modify: inline helpers, duplicate logic, nest conditionals deeply, use clever expressions and flags, and mix responsibilities. Remove comments and docstrings.",
}
REWRITE = """Here is a small Python codebase.

{code}

{style}

Hard requirements:
- Behaviour must stay exactly the same, including return values, error types, error messages, argument names, defaults and ordering.
- Every public name (modules, functions, classes, methods, attributes, parameters) must keep working exactly as now. Do not add public names; new helpers start with an underscore.
- No new dependencies and no new features.
{fmt}"""
def rewrite(files, style): return REWRITE.format(code=show(files), style={**STYLES, **BAD}[style], fmt=fmt("whole", files))
