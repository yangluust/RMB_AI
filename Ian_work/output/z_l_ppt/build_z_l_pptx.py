#!/usr/bin/env python3
"""Build the landscape Z-L diagnostic deck."""
from pathlib import Path
import pandas as pd
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_AUTO_SIZE

BASE = Path("/Users/ianwang/Desktop/lumpy forecast CNY:USD Nov 2026/output/z_l_ppt")
STATS = pd.read_csv(BASE / "z_l_stats.csv").set_index("label")

NAVY = RGBColor(0x16, 0x26, 0x3D)
INK = RGBColor(0x26, 0x32, 0x3A)
MUTED = RGBColor(0x6A, 0x74, 0x7C)
TEAL = RGBColor(0x2E, 0x7D, 0x8F)
ORANGE = RGBColor(0xC6, 0x5D, 0x3B)
PAPER = RGBColor(0xF7, 0xF4, 0xEC)
PANEL = RGBColor(0xFF, 0xFD, 0xF7)
BORDER = RGBColor(0xD8, 0xD2, 0xC4)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
LIGHT_BLUE = RGBColor(0xE8, 0xF0, 0xF5)
LIGHT_ORANGE = RGBColor(0xF8, 0xEA, 0xE4)

FONT_TITLE = "Georgia"
FONT_BODY = "Arial"
FONT_MONO = "Consolas"

prs = Presentation()
prs.slide_width = Inches(13.333)
prs.slide_height = Inches(7.5)
BLANK = prs.slide_layouts[6]


def add_bg(slide):
    bg = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, prs.slide_width, prs.slide_height)
    bg.fill.solid(); bg.fill.fore_color.rgb = PAPER; bg.line.fill.background()
    # top accent
    bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, prs.slide_width, Inches(0.07))
    bar.fill.solid(); bar.fill.fore_color.rgb = TEAL; bar.line.fill.background()
    # bottom rule
    line = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.55), Inches(7.12), Inches(12.2), Inches(0.012))
    line.fill.solid(); line.fill.fore_color.rgb = BORDER; line.line.fill.background()


def tb(slide, x, y, w, h, text, size=14, bold=False, color=INK, font=FONT_BODY,
       align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP, spacing=1.0):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = box.text_frame
    tf.word_wrap = True
    tf.auto_size = MSO_AUTO_SIZE.NONE
    tf.margin_left = 0; tf.margin_right = 0; tf.margin_top = 0; tf.margin_bottom = 0
    tf.vertical_anchor = anchor
    p = tf.paragraphs[0]
    p.alignment = align
    p.line_spacing = spacing
    r = p.add_run(); r.text = text
    r.font.size = Pt(size); r.font.bold = bold; r.font.color.rgb = color; r.font.name = font
    return box


def rich_tb(slide, x, y, w, h, lines, spacing=1.05):
    """lines: list of (text, size, bold, color, font)"""
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = box.text_frame; tf.word_wrap = True; tf.auto_size = MSO_AUTO_SIZE.NONE
    tf.margin_left = 0; tf.margin_right = 0; tf.margin_top = 0; tf.margin_bottom = 0
    for i, (text, size, bold, color, font) in enumerate(lines):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.line_spacing = spacing
        r = p.add_run(); r.text = text
        r.font.size = Pt(size); r.font.bold = bold; r.font.color.rgb = color; r.font.name = font
    return box


def panel(slide, x, y, w, h, fill=PANEL, line=BORDER, radius=0.02):
    shp = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    shp.fill.solid(); shp.fill.fore_color.rgb = fill
    shp.line.color.rgb = line; shp.line.width = Pt(0.8)
    shp.adjustments[0] = radius
    return shp


def page_no(slide, n, total=3):
    tb(slide, 12.35, 7.2, 0.55, 0.25, f"{n} / {total}", size=9, color=MUTED, align=PP_ALIGN.RIGHT)


def footer(slide, text):
    tb(slide, 0.55, 7.2, 11.2, 0.25, text, size=7.5, color=MUTED)


def pic(slide, path, x, y, w):
    slide.shapes.add_picture(str(path), Inches(x), Inches(y), width=Inches(w))


def add_table(slide, x, y, w, h, data, col_widths, header_fill=NAVY, header_color=WHITE,
              font_size=9.5, header_size=8.8, row_height=0.38):
    rows, cols = len(data), len(data[0])
    shape = slide.shapes.add_table(rows, cols, Inches(x), Inches(y), Inches(w), Inches(h))
    table = shape.table
    table.first_row = True
    for i, cw in enumerate(col_widths):
        table.columns[i].width = Inches(cw)
    for r in range(rows):
        table.rows[r].height = Inches(row_height)
        for c in range(cols):
            cell = table.cell(r, c)
            cell.margin_left = Inches(0.06); cell.margin_right = Inches(0.04)
            cell.margin_top = Inches(0.02); cell.margin_bottom = Inches(0.02)
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            cell.fill.solid()
            cell.fill.fore_color.rgb = header_fill if r == 0 else (WHITE if r % 2 else LIGHT_BLUE)
            tf = cell.text_frame; tf.word_wrap = True
            p = tf.paragraphs[0]
            p.alignment = PP_ALIGN.LEFT if c == 0 else PP_ALIGN.CENTER
            run = p.add_run(); run.text = str(data[r][c])
            run.font.size = Pt(header_size if r == 0 else font_size)
            run.font.bold = (r == 0)
            run.font.color.rgb = header_color if r == 0 else INK
            run.font.name = FONT_BODY
    return table


# =====================================================================
# Slide 1
# =====================================================================
s = prs.slides.add_slide(BLANK); add_bg(s)
tb(s, 0.55, 0.32, 8.8, 0.3, "Z–L DIAGNOSTIC  ·  CUMULATIVE VS DAILY FD", size=10, bold=True, color=TEAL, font=FONT_BODY)
tb(s, 0.55, 0.62, 9.6, 0.95, "Cumulative FD inherits spell age;\ndaily FD does not", size=27, bold=True, color=NAVY, font=FONT_TITLE, spacing=1.02)
tb(s, 0.58, 1.58, 9.4, 0.3, "Mean and dispersion of Z by forecast age (Lbin)  ·  M2 base sample, 232,178 rows", size=12, color=MUTED)

panel(s, 0.42, 1.95, 8.75, 4.95, fill=WHITE, line=BORDER, radius=0.01)
pic(s, BASE / "z_l_2x2.png", 0.52, 2.03, 8.55)

# right stat panel
panel(s, 9.38, 1.95, 3.45, 4.95, fill=PANEL, line=BORDER, radius=0.025)
tb(s, 9.62, 2.12, 3.0, 0.25, "AGE SHARE OF Z VARIATION", size=8.5, bold=True, color=TEAL)
# stat 1
tb(s, 9.62, 2.40, 1.7, 0.55, "33.1%", size=27, bold=True, color=RGBColor(0x1F,0x4E,0x79), font=FONT_TITLE)
tb(s, 11.05, 2.42, 1.55, 0.25, "Zcum−", size=10, bold=True, color=RGBColor(0x1F,0x4E,0x79))
tb(s, 11.05, 2.64, 1.55, 0.25, "R² on Lbin", size=8.5, color=MUTED)
# stat 2
tb(s, 9.62, 3.05, 1.7, 0.55, "2.8%", size=25, bold=True, color=RGBColor(0x5B,0x8D,0xB8), font=FONT_TITLE)
tb(s, 11.05, 3.07, 1.55, 0.25, "Zcum+", size=10, bold=True, color=RGBColor(0x5B,0x8D,0xB8))
tb(s, 11.05, 3.29, 1.55, 0.25, "R² on Lbin", size=8.5, color=MUTED)
# stat 3
tb(s, 9.62, 3.70, 1.8, 0.55, "<0.1%", size=25, bold=True, color=ORANGE, font=FONT_TITLE)
tb(s, 11.05, 3.72, 1.55, 0.25, "Zdaily±", size=10, bold=True, color=ORANGE)
tb(s, 11.05, 3.94, 1.55, 0.25, "R² on Lbin", size=8.5, color=MUTED)
# divider
ln = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(9.62), Inches(4.34), Inches(2.92), Inches(0.012))
ln.fill.solid(); ln.fill.fore_color.rgb = BORDER; ln.line.fill.background()
rich_tb(s, 9.62, 4.50, 2.95, 2.1, [
    ("Cumulative Z− is mechanically tied to spell length.", 10.2, True, INK, FONT_BODY),
    ("Daily Z is flat.", 10.2, False, MUTED, FONT_BODY),
    ("Z+ is weaker in mean, but its SD doubles.", 10.2, False, MUTED, FONT_BODY),
], spacing=1.15)
tb(s, 9.62, 6.40, 2.95, 0.3, "R² from Z ~ Lbin dummies; no FE.", size=7.8, color=MUTED)
footer(s, "Source: M2 base sample; Z in 100bp units. Lbin = days since last revision. Means/SDs computed within Lbin.")
page_no(s, 1)

# =====================================================================
# Slide 2
# =====================================================================
s = prs.slides.add_slide(BLANK); add_bg(s)
tb(s, 0.55, 0.32, 8.8, 0.3, "Z–L DIAGNOSTIC  ·  HOW MUCH IS AGE?", size=10, bold=True, color=TEAL)
tb(s, 0.55, 0.62, 10.8, 0.8, "How much of Z is explained by age?", size=27, bold=True, color=NAVY, font=FONT_TITLE)
tb(s, 0.58, 1.45, 11.8, 0.3, "R² of Z on Lbin dummies  ·  same M2 base sample  ·  cumulative vs daily", size=12, color=MUTED)

panel(s, 0.42, 1.86, 7.35, 3.95, fill=WHITE, line=BORDER, radius=0.01)
pic(s, BASE / "z_l_r2.png", 0.55, 1.96, 7.1)

# table
labels = ["Zcum−", "Zcum+", "Zdaily−", "Zdaily+"]
rows = [["Z", "R²", "Mean 1–10", "Mean 148+", "SD 1–10", "SD 148+"]]
for lab in labels:
    r = STATS.loc[lab]
    rows.append([lab, f"{r.r2_lbin:.4f}" if r.r2_lbin < .01 else f"{r.r2_lbin:.3f}",
                 f"{r.mean_1_10:.3f}", f"{r.mean_148:.3f}",
                 f"{r.sd_1_10:.3f}", f"{r.sd_148:.3f}"])
add_table(s, 7.95, 1.95, 4.95, 2.55, rows, [0.95, 0.70, 0.82, 0.82, 0.72, 0.70],
          font_size=9.2, header_size=8.3, row_height=0.38)
tb(s, 7.98, 4.58, 4.9, 0.55, "Zcum−: 33% of variation is age-explained.\nZdaily±: essentially 0%.", size=9.2, color=INK, spacing=1.1)
tb(s, 7.98, 5.15, 4.9, 0.3, "No FE; Lbin dummies only.", size=7.8, color=MUTED)

# bottom read box
panel(s, 0.55, 6.10, 12.25, 0.82, fill=RGBColor(0xE8,0xF2,0xF4), line=RGBColor(0xB7,0xD4,0xDA), radius=0.02)
rich_tb(s, 0.78, 6.22, 11.8, 0.6, [
    ("Read: ", 10.2, True, TEAL, FONT_BODY),
    ("cumulative Z− is mechanically age-dependent; daily Z is not. The Z−/Z+ asymmetry is real — report it rather than forcing symmetry.", 10.2, False, INK, FONT_BODY),
], spacing=1.0)
footer(s, "Source: M2 base sample; R² from Z on Lbin dummies (no FE). Z in 100bp units.")
page_no(s, 2)

# =====================================================================
# Slide 3
# =====================================================================
s = prs.slides.add_slide(BLANK); add_bg(s)
tb(s, 0.55, 0.32, 8.8, 0.3, "IMPLICATION  ·  M1–M4", size=10, bold=True, color=TEAL)
tb(s, 0.55, 0.62, 10.8, 0.8, "What this means for M1–M4", size=27, bold=True, color=NAVY, font=FONT_TITLE)
tb(s, 0.58, 1.45, 11.8, 0.3, "Cumulative FD is not age-neutral; daily FD is. M2/M3 are conditional on Lbin.", size=12, color=MUTED)

boxes = [
    ("M1", "No Lbin.", "Cumulative Z coefficient mixes within-age and between-age variation; not a within-forecaster effect.", RGBColor(0x1F,0x4E,0x79)),
    ("M2", "+ Lbin.", "Age component absorbed; only Du Z− remains marginal (+0.154, t=2.61). Z+ and Dd are null.", RGBColor(0x2E,0x7D,0x8F)),
    ("M3", "Daily Z + Lbin.", "No mechanical age link; all Z coefficients null. Daily flow adds no info beyond Lbin.", RGBColor(0xC6,0x5D,0x3B)),
    ("M4", "Age only.", "Strong profile: Dd +1.997 (16.22); Du +1.222 (12.46). Age is the robust block.", RGBColor(0xB0,0x8A,0x2E)),
]
positions = [(0.55, 1.80), (6.75, 1.80), (0.55, 4.10), (6.75, 4.10)]
for (label, head, body, accent), (x, y) in zip(boxes, positions):
    panel(s, x, y, 5.95, 2.05, fill=PANEL, line=BORDER, radius=0.02)
    # accent strip
    strip = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(y), Inches(0.08), Inches(2.05))
    strip.fill.solid(); strip.fill.fore_color.rgb = accent; strip.line.fill.background()
    tb(s, x + 0.22, y + 0.18, 0.7, 0.28, label, size=10, bold=True, color=accent)
    tb(s, x + 0.78, y + 0.15, 4.9, 0.35, head, size=14.5, bold=True, color=NAVY, font=FONT_TITLE)
    tb(s, x + 0.22, y + 0.70, 5.45, 1.05, body, size=10.2, color=INK, spacing=1.15)

# bottom line
panel(s, 0.55, 6.35, 12.25, 0.62, fill=RGBColor(0x16,0x26,0x3D), line=RGBColor(0x16,0x26,0x3D), radius=0.02)
rich_tb(s, 0.78, 6.45, 11.8, 0.4, [
    ("Bottom line: ", 10.4, True, RGBColor(0xF4,0xD9,0x8B), FONT_BODY),
    ("cumulative Z−'s association is largely age composition; daily FD has no independent signal.", 10.4, False, WHITE, FONT_BODY),
], spacing=1.0)
tb(s, 0.55, 7.02, 8.0, 0.2, "Mechanical diagnostic, not causal.", size=7.8, color=MUTED)
page_no(s, 3)

# speaker notes
notes = [
    "R² from Z on Lbin dummies, no FE. Zcum− 0.331, Zcum+ 0.028, Zdaily− 0.0006, Zdaily+ 0.0005. Means/SDs within Lbin; Z in 100bp units. Cumulative Z− rises strongly with L; daily Z is flat.",
    "Table: Zcum− R²=.331, mean .078→2.461, SD .172→2.193. Zcum+ R²=.028, mean .042→.054, SD .086→.171. Zdaily− R²=.0006; Zdaily+ R²=.0005. Emphasize the Z−/Z+ asymmetry rather than forcing a symmetric story.",
    "M1 omits Lbin, so its cumulative Z coefficient mixes within-age and between-age variation. M2 adds Lbin; only Du Z− +0.154 (t=2.61) remains marginal. M3 daily Z + Lbin is null. M4 shows a strong age profile. This is a design diagnostic, not a causal claim.",
]
for slide, note in zip(prs.slides, notes):
    slide.notes_slide.notes_text_frame.text = note

out = BASE / "z_l_diagnostic_deck.pptx"
prs.save(out)
print(out, out.stat().st_size)
