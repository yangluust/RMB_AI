#!/usr/bin/env python3
"""Build the two-page Chinese Z-L deck."""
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

FONT_TITLE = "Songti SC"
FONT_BODY = "PingFang SC"
FONT_NUM = "Arial"

prs = Presentation()
prs.slide_width = Inches(13.333)
prs.slide_height = Inches(7.5)
BLANK = prs.slide_layouts[6]


def add_bg(slide):
    bg = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, prs.slide_width, prs.slide_height)
    bg.fill.solid(); bg.fill.fore_color.rgb = PAPER; bg.line.fill.background()
    bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, prs.slide_width, Inches(0.07))
    bar.fill.solid(); bar.fill.fore_color.rgb = TEAL; bar.line.fill.background()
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


def page_no(slide, n, total=2):
    tb(slide, 12.35, 7.2, 0.55, 0.25, f"{n} / {total}", size=9, color=MUTED, align=PP_ALIGN.RIGHT)


def footer(slide, text):
    tb(slide, 0.55, 7.2, 11.2, 0.25, text, size=7.5, color=MUTED)


def add_table(slide, x, y, w, h, data, col_widths, font_size=8.2, header_size=7.7, row_height=0.38):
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
            cell.margin_left = Inches(0.05); cell.margin_right = Inches(0.03)
            cell.margin_top = Inches(0.015); cell.margin_bottom = Inches(0.015)
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            cell.fill.solid()
            cell.fill.fore_color.rgb = NAVY if r == 0 else (WHITE if r % 2 else LIGHT_BLUE)
            tf = cell.text_frame; tf.word_wrap = True
            p = tf.paragraphs[0]
            p.alignment = PP_ALIGN.LEFT if c == 0 else PP_ALIGN.CENTER
            run = p.add_run(); run.text = str(data[r][c])
            run.font.size = Pt(header_size if r == 0 else font_size)
            run.font.bold = (r == 0)
            run.font.color.rgb = WHITE if r == 0 else INK
            run.font.name = FONT_BODY
    return table


# =====================================================================
# Slide 1
# =====================================================================
s = prs.slides.add_slide(BLANK); add_bg(s)
tb(s, 0.55, 0.32, 9.5, 0.3, "Z–L 诊断  ·  累积 FD vs 单日 FD", size=10, bold=True, color=TEAL)
tb(s, 0.55, 0.62, 10.2, 1.0, "累积偏离继承了预测年龄；\n单日偏离没有", size=26, bold=True, color=NAVY, font=FONT_TITLE, spacing=1.02)
tb(s, 0.58, 1.58, 9.6, 0.3, "按预测年龄（Lbin）的 Z 均值与离散度  ·  M2 base sample，232,178 行", size=11.5, color=MUTED)

panel(s, 0.42, 1.95, 8.75, 4.95, fill=WHITE, line=BORDER, radius=0.01)
s.shapes.add_picture(str(BASE / "z_l_cn_2x2.png"), Inches(0.52), Inches(2.03), width=Inches(8.55))

# right stat panel
panel(s, 9.38, 1.95, 3.45, 4.95, fill=PANEL, line=BORDER, radius=0.025)
tb(s, 9.62, 2.12, 3.0, 0.25, "预测年龄对 Z 变异的解释份额", size=8.5, bold=True, color=TEAL)
tb(s, 9.62, 2.40, 1.7, 0.55, "33.1%", size=27, bold=True, color=RGBColor(0x1F,0x4E,0x79), font=FONT_NUM)
tb(s, 11.05, 2.42, 1.55, 0.25, "Zcum−", size=10, bold=True, color=RGBColor(0x1F,0x4E,0x79), font=FONT_NUM)
tb(s, 11.05, 2.64, 1.55, 0.25, "R²(Lbin)", size=8.5, color=MUTED)
tb(s, 9.62, 3.05, 1.7, 0.55, "2.8%", size=25, bold=True, color=RGBColor(0x5B,0x8D,0xB8), font=FONT_NUM)
tb(s, 11.05, 3.07, 1.55, 0.25, "Zcum+", size=10, bold=True, color=RGBColor(0x5B,0x8D,0xB8), font=FONT_NUM)
tb(s, 11.05, 3.29, 1.55, 0.25, "R²(Lbin)", size=8.5, color=MUTED)
tb(s, 9.62, 3.70, 1.8, 0.55, "<0.1%", size=25, bold=True, color=ORANGE, font=FONT_NUM)
tb(s, 11.05, 3.72, 1.55, 0.25, "Zdaily±", size=10, bold=True, color=ORANGE, font=FONT_NUM)
tb(s, 11.05, 3.94, 1.55, 0.25, "R²(Lbin)", size=8.5, color=MUTED)
ln = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(9.62), Inches(4.34), Inches(2.92), Inches(0.012))
ln.fill.solid(); ln.fill.fore_color.rgb = BORDER; ln.line.fill.background()
rich_tb(s, 9.62, 4.50, 2.95, 2.1, [
    ("累积 Z− 与预测年龄机械相关。", 10.2, True, INK, FONT_BODY),
    ("单日 Z 基本平坦。", 10.2, False, MUTED, FONT_BODY),
    ("Z+ 均值较弱，但标准差约翻倍。", 10.2, False, MUTED, FONT_BODY),
], spacing=1.15)
tb(s, 9.62, 6.38, 2.95, 0.3, "R² 来自 Z 对 Lbin dummies 的 OLS；无 FE。", size=7.6, color=MUTED)
footer(s, "来源：M2 base sample；Z 单位 100bp。Lbin = 距上次修订天数；均值/标准差按 Lbin 计算。")
page_no(s, 1)

# =====================================================================
# Slide 2
# =====================================================================
s = prs.slides.add_slide(BLANK); add_bg(s)
tb(s, 0.55, 0.32, 9.5, 0.3, "Z–L 诊断  ·  预测年龄解释了多少？", size=10, bold=True, color=TEAL)
tb(s, 0.55, 0.62, 10.8, 0.8, "Z 的变异有多少由预测年龄解释？", size=26, bold=True, color=NAVY, font=FONT_TITLE)
tb(s, 0.58, 1.45, 11.8, 0.3, "Z 对 Lbin dummies 的 R²  ·  同一 M2 base sample  ·  累积 vs 单日", size=11.5, color=MUTED)

panel(s, 0.42, 1.86, 7.35, 3.95, fill=WHITE, line=BORDER, radius=0.01)
s.shapes.add_picture(str(BASE / "z_l_cn_r2.png"), Inches(0.55), Inches(1.96), width=Inches(7.1))

labels = ["Zcum−", "Zcum+", "Zdaily−", "Zdaily+"]
rows = [["Z", "R²", "均值 1–10", "均值 148+", "标准差 1–10", "标准差 148+"]]
for lab in labels:
    r = STATS.loc[lab]
    rows.append([lab, f"{r.r2_lbin:.4f}" if r.r2_lbin < .01 else f"{r.r2_lbin:.3f}",
                 f"{r.mean_1_10:.3f}", f"{r.mean_148:.3f}",
                 f"{r.sd_1_10:.3f}", f"{r.sd_148:.3f}"])
add_table(s, 7.95, 1.95, 4.95, 2.55, rows, [0.9, 0.64, 0.85, 0.86, 0.86, 0.84],
          font_size=8.0, header_size=7.2, row_height=0.38)
tb(s, 7.98, 4.58, 4.9, 0.55, "Zcum−：33% 的变异可由预测年龄解释。\nZdaily±：基本为 0%。", size=9.0, color=INK, spacing=1.1)
tb(s, 7.98, 5.15, 4.9, 0.3, "无 FE；仅 Lbin dummies。", size=7.6, color=MUTED)

panel(s, 0.55, 6.10, 12.25, 0.82, fill=RGBColor(0xE8,0xF2,0xF4), line=RGBColor(0xB7,0xD4,0xDA), radius=0.02)
rich_tb(s, 0.78, 6.22, 11.8, 0.6, [
    ("读法：", 10.0, True, TEAL, FONT_BODY),
    ("累积 Z− 的变异有 33% 可由预测年龄 bins 解释；单日 Z 基本为 0。Z−/Z+ 的不对称是真实的——应如实报告，不要强行对称。", 10.0, False, INK, FONT_BODY),
], spacing=1.0)
footer(s, "来源：M2 base sample；R² 来自 Z 对 Lbin dummies 的 OLS（无 FE）；Z 单位 100bp。")
page_no(s, 2)

notes = [
    "R² 来自 Z 对 Lbin dummies 的 OLS，无 FE。Zcum− 0.331，Zcum+ 0.028，Zdaily− 0.0006，Zdaily+ 0.0005。均值/标准差按 Lbin 计算；Z 单位 100bp。累积 Z− 随 L 强烈上升；单日 Z 基本平坦。",
    "Zcum−：R²=.331，均值 .078→2.461，标准差 .172→2.193。Zcum+：R²=.028，均值 .042→.054，标准差 .086→.171。Zdaily−：R²=.0006；Zdaily+：R²=.0005。强调 Z−/Z+ 的不对称，不要强行对称。",
]
for slide, note in zip(prs.slides, notes):
    slide.notes_slide.notes_text_frame.text = note

out = BASE / "z_l_diagnostic_cn_2p.pdf"
pptx_out = BASE / "z_l_diagnostic_cn_2p.pptx"
prs.save(pptx_out)
print(pptx_out, pptx_out.stat().st_size)
