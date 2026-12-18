"""Render report/content.py to LaTeX in the proposal's ICLR 2023 style.  python report/build_tex.py OUT.tex"""
import os, re, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import content as C

SPECIAL = {"\\": r"\textbackslash{}", "&": r"\&", "%": r"\%", "$": r"\$", "#": r"\#", "_": r"\_", "{": r"\{", "}": r"\}", "~": r"\textasciitilde{}", "^": r"\textasciicircum{}"}
def esc(t): return "".join(SPECIAL.get(ch, ch) for ch in t)
def inline(t):
    """markup -> LaTeX: code and math first (kept verbatim), then escaping, then bold / italic / citations / quotes"""
    keep = []
    def stash(s): keep.append(s); return f"\x00{len(keep) - 1}\x00"
    t = re.sub(r"`([^`]+)`", lambda m: stash(r"\texttt{" + esc(m[1]) + "}"), t)
    t = re.sub(r"\$([^$]+)\$", lambda m: stash("$" + m[1] + "$"), t)
    t = re.sub(r"\[@([^\]]+)\]", lambda m: stash(r"~\citep{" + m[1] + "}"), t)
    t = esc(t)
    t = re.sub(r"\*\*(.+?)\*\*", r"\\textbf{\1}", t); t = re.sub(r"\*(.+?)\*", r"\\emph{\1}", t); t = re.sub(r'"(.+?)"', r"``\1''", t)
    t = re.sub(r"\s+(\x00\d+\x00)", lambda m: m[1] if keep[int(m[1].strip(chr(0)))].startswith("~") else " " + m[1], t)
    return re.sub(r"\x00(\d+)\x00", lambda m: keep[int(m[1])], t)
def cell(t, key):
    s = inline(t)
    return s
def table(key):
    T = C.TABLES[key]; n = len(T["header"]); tot = 0.98
    cols = "".join(f">{{\\raggedright\\arraybackslash}}p{{{w / 100 * tot:.3f}\\linewidth-2\\tabcolsep}}" for w in T["widths"])
    size = r"\small"
    L = [r"\begin{table}[t]", r"\caption{" + inline(re.sub(r"^Table \d+: ", "", T["caption"])) + "}", r"\label{tab:" + key + "}", r"\centering", size, r"\renewcommand{\arraystretch}{1.15}",
         r"\begin{tabular}{" + cols + "}", r"\toprule", " & ".join(r"\textbf{" + inline(h) + "}" for h in T["header"]) + r" \\", r"\midrule"]
    L += [" & ".join(cell(c, key) for c in r) + r" \\" for r in T["rows"]]
    return "\n".join(L + [r"\bottomrule", r"\end{tabular}", r"\end{table}"])
def blocks(B):
    out = []
    for b in B:
        k = b[0]
        if k == "p": out.append(inline(b[1]) + "\n")
        elif k == "sub": out.append(r"\subsection{" + inline(b[1]) + "}")
        elif k in ("bullets", "numbered"): env = "itemize" if k == "bullets" else "enumerate"; out.append(f"\\begin{{{env}}}\n" + "\n".join(r"\item " + inline(x) for x in b[1]) + f"\n\\end{{{env}}}\n")
        elif k == "eq": out.append(r"\begin{equation}" + "\n" + b[1] + "\n" + r"\end{equation}")
        elif k == "table": out.append(table(b[1]) + "\n")
        elif k == "code": out.append(r"\begin{quote}\texttt{" + esc(b[1]) + "}\end{quote}")
    return "\n".join(out)
def ref_text(t): return esc(t)
tables_cited = lambda s: re.sub(r"Tables? (\d)( and (\d))?", lambda m: ("Tables~" if m[2] else "Table~") + r"\ref{tab:" + list(C.TABLES)[int(m[1]) - 1] + "}" + (r" and~\ref{tab:" + list(C.TABLES)[int(m[3]) - 1] + "}" if m[2] else ""), s)
def section_refs(s): return re.sub(r"Section (\d+(?:\.\d+)?)", r"Section~\1", s)
body = "\n\n".join(r"\section{" + h + "}\n" + blocks(B) for h, B in C.SECTIONS)
body = section_refs(tables_cited(body))
bib = "\n".join(f"\\bibitem[{esc(a)}({y})]{{{k}}}\n{ref_text(t)}" for k, a, y, t in C.REFS)
doc = r"""% Project report, generated from report/content.py by report/build_tex.py (edit the content there, then rebuild).
% Compile with pdflatex next to iclr2023_conference.sty (copied into this folder).
\documentclass{article}
\usepackage{iclr2023_conference,times}
\usepackage[T1]{fontenc}
\usepackage[utf8]{inputenc}
\usepackage{amsmath,amssymb}
\usepackage{booktabs,array,calc}
\usepackage[hidelinks]{hyperref}
\usepackage{url}
\DeclareUnicodeCharacter{2212}{\ensuremath{-}}
\DeclareUnicodeCharacter{2192}{\ensuremath{\rightarrow}}
\DeclareUnicodeCharacter{03B2}{\ensuremath{\beta}}
\DeclareUnicodeCharacter{03B8}{\ensuremath{\theta}}
\iclrfinalcopy

\title{""" + C.TITLE.replace("FIXI:", "FIXI:") + r"""}
\author{""" + esc(C.AUTHORS).replace(r"\&", r"\&") + r""" \\ """ + esc(C.AFFIL) + r"""}

\begin{document}
\maketitle
\lhead{""" + esc(C.HEADER).replace("–", "--") + r"""}

\begin{abstract}
""" + inline(C.ABSTRACT) + r"""
\end{abstract}

""" + body + r"""

\begin{thebibliography}{99}
""" + bib + r"""
\end{thebibliography}

\end{document}
"""
open(sys.argv[1], "w").write(doc); print("wrote", sys.argv[1], len(doc.splitlines()), "lines")
