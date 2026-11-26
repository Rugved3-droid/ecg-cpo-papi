"""Graphic Abstract for CRC: 16 x 10 cm, Arial bold >= 12 pt, lines 1.5 pt, colors only RGB(192,0,0) and RGB(38,38,38).
Title <= 110 characters; 'Key Question' and 'Conclusion' <= 75 characters each (checked below).
    python -I paper/crc/build/make_ga.py   -> paper/crc/Graphic_Abstract.pptx
"""
import json
from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.util import Cm, Pt

B = Path(__file__).resolve().parent; OUT = B.parent
N = json.load(open(B / "numbers.json", encoding="utf-8"))
RED, INK, WHITE = RGBColor(192, 0, 0), RGBColor(38, 38, 38), RGBColor(255, 255, 255)

TITLE = "ECG features did not add hemodynamic information beyond heart rate or surgical time in three open cohorts"
KQ = "Does the ECG track CO/CPO/PAPi beyond heart rate?"
CONC = "No consistent added value; design created signals"
assert len(TITLE) <= 110, len(TITLE)
assert len("Key Question: " + KQ) <= 75 + len("Key Question: "), len(KQ)
assert len(KQ) <= 75 and len(CONC) <= 75, (len(KQ), len(CONC))

prs = Presentation(); prs.slide_width, prs.slide_height = Cm(16), Cm(10)
s = prs.slides.add_slide(prs.slide_layouts[6])


def box(x, y, w, h, lines, size=12, color=INK, align=PP_ALIGN.LEFT, border=None, fill=None, anchor=MSO_ANCHOR.TOP):
    sh = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Cm(x), Cm(y), Cm(w), Cm(h))
    if fill:
        sh.fill.solid(); sh.fill.fore_color.rgb = fill
    else:
        sh.fill.background()
    if border:
        sh.line.color.rgb = border; sh.line.width = Pt(1.5)
    else:
        sh.line.fill.background()
    sh.shadow.inherit = False
    tf = sh.text_frame; tf.word_wrap = True; tf.vertical_anchor = anchor
    for m in ("margin_left", "margin_right"):
        setattr(tf, m, Cm(0.12))
    tf.margin_top = tf.margin_bottom = Cm(0.05)
    for i, ln in enumerate(lines):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph(); p.alignment = align
        segs = ln if isinstance(ln, list) else [(ln, color)]
        for txt, c in segs:
            r = p.add_run(); r.text = txt; f = r.font
            f.name = "Arial"; f.bold = True; f.size = Pt(size); f.color.rgb = c
    return sh


box(0.3, 0.2, 15.4, 1.35, [TITLE], align=PP_ALIGN.LEFT)
box(0.3, 1.6, 15.4, 0.6, [[("Key Question: ", RED), (KQ, INK)]])
cols = [("SCG-RHC", f"catheterization, n = {N['scg_p_n']}", ["Low CI: AUROC " + N["scg_lopo_ci22_E"], "Not supported"]),
        ("MIMIC-III", f"ICU test set, n = {N['mim_co_pat']}", ["CO error: no gain", "Benefit ruled out"]),
        ("VitalDB", f"transplant, n = {N['vdb_co_cases']}", ["ECG + time vs time:", "Δr " + N["vdb_co_ETvT"] + " (time explains)"])]
x = 0.3; w = 4.95; gap = 0.275
for name, sub, res in cols:
    box(x, 2.35, w, 0.62, [name], border=RED, color=RED, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
    box(x, 2.97, w, 2.2, [sub, ""] + res, border=RED, align=PP_ALIGN.CENTER)
    x += w + gap
box(0.3, 5.35, 15.4, 2.25, [[("Design traps that create false signal:", RED)],
                             "• random splits: R² " + N["nd_vdb_co_ok"] + " → " + N["nd_vdb_co_leak"],
                             "• leave-one-out AUROC of a no-signal model ≈ 0",
                             "• weak heart-rate comparator; future-based baseline"], border=INK)
box(0.3, 7.75, 15.4, 0.75, [[("Conclusion: ", RED), (CONC, INK)]], anchor=MSO_ANCHOR.MIDDLE)
box(0.3, 8.95, 15.4, 0.7, ["Graphic Abstract"], align=PP_ALIGN.RIGHT, anchor=MSO_ANCHOR.MIDDLE)
prs.save(OUT / "Graphic_Abstract.pptx")
print("title", len(TITLE), "KQ", len(KQ), "conclusion", len(CONC))
