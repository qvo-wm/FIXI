"""Draw the FIXI method-overview figure as an editable PowerPoint slide.

    python make_method_figure.py            -> method_overview.pptx (next to this script)

Open the .pptx in PowerPoint to edit it, then File > Save As > PDF (method_overview.pdf),
which the report includes. Needs python-pptx (pip install python-pptx).
"""
import os
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE, MSO_CONNECTOR
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.oxml.ns import qn

W, H = 8.0, 4.0                      # canvas (inches); the report scales it to the text width
FONT = "Arial"
INK = RGBColor(0x22, 0x22, 0x22)
GREY = RGBColor(0x59, 0x59, 0x59)
KIND = {                               # (fill, border) per kind of box
    "data":   (RGBColor(0xF2, 0xF2, 0xF2), RGBColor(0x7F, 0x7F, 0x7F)),
    "model":  (RGBColor(0xDC, 0xE9, 0xF5), RGBColor(0x2E, 0x5E, 0x8C)),
    "check":  (RGBColor(0xFC, 0xEB, 0xD3), RGBColor(0xB5, 0x76, 0x2A)),
    "result": (RGBColor(0xDF, 0xF0, 0xDF), RGBColor(0x3B, 0x7D, 0x3B)),
}

prs = Presentation()
prs.slide_width, prs.slide_height = Inches(W), Inches(H)
slide = prs.slides.add_slide(prs.slide_layouts[6])     # blank


def runs(par, spec, size, bold=False, color=INK):
    """spec: str, or list of str / (text, style) with style letters b=bold i=italic s=subscript"""
    for item in ([spec] if isinstance(spec, str) else spec):
        text, style = (item, "") if isinstance(item, str) else item
        r = par.add_run(); r.text = text
        f = r.font; f.name = FONT; f.size = Pt(size); f.color.rgb = color
        f.bold = bold or "b" in style; f.italic = "i" in style
        if "s" in style: r._r.get_or_add_rPr().set("baseline", "-25000")


def box(x, y, w, h, kind, title, lines=(), name=""):
    fill, line = KIND[kind]
    s = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    s.adjustments[0] = 0.12; s.name = name or (title if isinstance(title, str) else "box")
    s.fill.solid(); s.fill.fore_color.rgb = fill
    s.line.color.rgb = line; s.line.width = Pt(1); s.shadow.inherit = False
    tf = s.text_frame; tf.word_wrap = True; tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    tf.margin_left = tf.margin_right = Inches(0.05); tf.margin_top = tf.margin_bottom = Inches(0.03)
    p = tf.paragraphs[0]; p.alignment = PP_ALIGN.CENTER; runs(p, title, 11.5, bold=True)
    for ln in lines:
        p = tf.add_paragraph(); p.alignment = PP_ALIGN.CENTER; p.space_before = Pt(1.5); runs(p, ln, 10, color=GREY)
    return s


def panel(x, y, w, h, label):
    s = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    s.adjustments[0] = 0.04; s.name = "panel " + label[:3]
    s.fill.solid(); s.fill.fore_color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
    s.line.color.rgb = RGBColor(0xBF, 0xBF, 0xBF); s.line.width = Pt(0.75); s.line.dash_style = 4  # dash
    s.shadow.inherit = False
    t = slide.shapes.add_textbox(Inches(x + 0.08), Inches(y + 0.04), Inches(w - 0.16), Inches(0.26))
    t.name = "label " + label[:3]; tf = t.text_frame; tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    runs(tf.paragraphs[0], label, 11.5, bold=True)


def arrow(x1, y1, x2, y2, text=None, dashed=False):
    c = slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(x1), Inches(y1), Inches(x2), Inches(y2))
    c.line.color.rgb = GREY; c.line.width = Pt(1.25)
    if dashed: c.line.dash_style = 4
    ln = c.line._get_or_add_ln(); tail = ln.makeelement(qn("a:tailEnd"), {"type": "triangle", "w": "med", "len": "med"}); ln.append(tail)
    if text:
        t = slide.shapes.add_textbox(Inches(min(x1, x2) - 0.3), Inches(min(y1, y2) - 0.2), Inches(abs(x2 - x1) + 0.6), Inches(0.18))
        tf = t.text_frame; tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
        p = tf.paragraphs[0]; p.alignment = PP_ALIGN.CENTER; runs(p, text, 7.5, color=GREY)


def note(x, y, w, spec, size=7.5, align=PP_ALIGN.CENTER):
    t = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(0.2))
    tf = t.text_frame; tf.word_wrap = True; tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    p = tf.paragraphs[0]; p.alignment = align; runs(p, spec, size, color=GREY)


x_, xp_, R = [("x", "i")], [("x′", "i")], [("R", "i"), ("θ", "is")]

# ---------------------------------------------------------------- (a) building training data
PA = (0.05, 0.05, 5.65, 1.8)
panel(*PA, "(a) Building training data")
by, bh, bw, g = 0.42, 1.3, 1.18, 0.22
xs = [PA[0] + 0.12 + i * (bw + g) for i in range(4)]
box(xs[0], by, bw, bh, "data", "Original program", ["training set"])
box(xs[1], by, bw, bh, "model", "Candidate rewrites", ["larger LLMs,", "4 styles"])
# check V, then score D, stacked in the third column
box(xs[2], by, bw, 0.6, "check", "Behaviour check", ["else dropped"])
box(xs[2], by + 0.7, bw, 0.6, "check", "LM-CC score")
box(xs[3], by, bw, bh, "data", "Training data",
    ["by LM-CC:", "SFT targets,", "DPO pairs"])
arrow(xs[0] + bw, by + bh / 2, xs[1], by + bh / 2)
arrow(xs[1] + bw, by + 0.3, xs[2], by + 0.3)                      # teacher -> V
arrow(xs[2] + bw / 2, by + 0.6, xs[2] + bw / 2, by + 0.7)          # V -> D
arrow(xs[2] + bw, by + 1.0, xs[3], by + 1.0)                       # D -> pairs

# ---------------------------------------------------------------- (b) training
PB = (5.78, 0.05, 2.17, 1.8)
panel(*PB, "(b) Training")
bx, bw2, sw = PB[0] + 0.12, PB[2] - 0.24, 0.82
box(bx, 0.40, bw2, 0.44, "model", "Qwen2.5-Coder-1.5B", ["LoRA"])
box(bx, 0.98, sw, 0.3, "model", "SFT")
box(bx + bw2 - sw, 0.98, sw, 0.3, "model", "DPO")
box(bx, 1.42, bw2, 0.34, "model", "FIXI rewriter")
arrow(bx + sw / 2, 0.84, bx + sw / 2, 0.98)
arrow(bx + sw, 1.13, bx + bw2 - sw, 1.13)
arrow(bx + bw2 - sw / 2, 1.28, bx + bw2 - sw / 2, 1.42)
arrow(bx + sw / 2, 1.28, bx + sw / 2, 1.42)                        # SFT alone is a rewriter too
arrow(xs[3] + bw, 0.62, bx, 0.62)                                  # training pairs -> student

# ---------------------------------------------------------------- (c) evaluation
PC = (0.05, 1.95, 7.9, 2.0)
panel(*PC, "(c) Evaluation on held-out code")
cw, g3 = 1.05, 0.2
cx = [PC[0] + 0.12 + i * (cw + g3) for i in range(4)]
ox = cx[3] + cw + 0.38; ow = PC[0] + PC[2] - 0.12 - ox
r1y, r1h, r2y, r2h = 2.32, 0.55, 2.97, 0.9
cy, ch = 2.32, 0.8                                  # main chain
oy, oh = 3.27, 0.53                                 # oracle pair row (Study 2)
box(cx[0], cy, cw, oy + oh - cy, "data", "Unseen program", ["test set"])
box(cx[1], cy, cw, ch, "model", "Rewrite", ["prompts or", "FIXI"])
box(cx[2], cy, cw, ch, "check", "Behaviour check", ["else keep", "original"])
box(cx[3], cy, cw, ch, "data", "Rewritten program")
for i in range(3):
    arrow(cx[i] + cw, cy + ch / 2, cx[i + 1], cy + ch / 2)
box(cx[1], oy, cx[3] + cw - cx[1], oh, "data", "Lowest- vs highest-LM-CC rewrite",
    ["of each program, by a larger LLM"])
arrow(cx[0] + cw, oy + oh / 2, cx[1], oy + oh / 2)
box(ox, r1y, ow, r1h, "result", "LM-CC change",
    ["rewrite vs original"])
box(ox, r2y, ow, r2h, "result", "Reader accuracy",
    ["4 frozen LLMs,", "rewrite vs original"])
arrow(cx[3] + cw, cy + ch / 2, ox, r1y + r1h / 2)
arrow(cx[3] + cw, cy + ch / 2, ox, r2y + 0.3)
arrow(cx[3] + cw, oy + oh / 2, ox, oy + oh / 2)

out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "method_overview.pptx")
prs.save(out); print("wrote", out)
