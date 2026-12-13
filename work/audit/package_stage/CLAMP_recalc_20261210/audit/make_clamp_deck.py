# -*- coding: utf-8 -*-
"""Build the CLAMP 海南复算与 S25 复刻讲解 PPT."""
import os
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE
from pptx.oxml.ns import qn
from pptx.chart.data import CategoryChartData
from pptx.enum.chart import XL_CHART_TYPE

OUT = r"C:/Users/ASUS/Documents/ChatGPT/clamp/outputs/clamp_hainan/CLAMP复算与S25复刻_讲解.pptx"

INK = RGBColor(0x10, 0x2A, 0x43)
TEAL = RGBColor(0x1F, 0x7A, 0x8C)
ORANGE = RGBColor(0xE8, 0xA3, 0x3D)
BG = RGBColor(0xF7, 0xF9, 0xFB)
BORDER = RGBColor(0xE1, 0xE7, 0xED)
MUTED = RGBColor(0x62, 0x7D, 0x98)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
RED = RGBColor(0xB4, 0x23, 0x18)
AMBER = RGBColor(0xB5, 0x7A, 0x00)
GREEN = RGBColor(0x1E, 0x7B, 0x4D)
GREEN_BG = RGBColor(0xE6, 0xF4, 0xEA)
AMBER_BG = RGBColor(0xFD, 0xF3, 0xE3)
RED_BG = RGBColor(0xFD, 0xE8, 0xE6)
FONT = "Microsoft YaHei"


def _set_ea(run, name=FONT):
    rPr = run._r.get_or_add_rPr()
    ea = rPr.find(qn("a:ea"))
    if ea is None:
        ea = rPr.makeelement(qn("a:ea"), {})
        rPr.append(ea)
    ea.set("typeface", name)


def style_run(run, size=14, bold=False, color=INK, italic=False):
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.italic = italic
    run.font.color.rgb = color
    run.font.name = FONT
    _set_ea(run)


def text(slide, s, x, y, w, h, size=14, bold=False, color=INK,
         align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP, spacing=1.12):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    p = tf.paragraphs[0]
    p.alignment = align
    p.line_spacing = spacing
    r = p.add_run()
    r.text = s
    style_run(r, size, bold, color)
    return tb


def rich(slide, parts, x, y, w, h, size=13, spacing=1.15, gap=6):
    """parts: list of (label, body) rows; label bold, body normal."""
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    first = True
    for label, body in parts:
        p = tf.paragraphs[0] if first else tf.add_paragraph()
        first = False
        p.line_spacing = spacing
        p.space_after = Pt(gap)
        if label:
            r1 = p.add_run(); r1.text = label
            style_run(r1, size, True, INK)
        r2 = p.add_run(); r2.text = body
        style_run(r2, size, False, INK)
    return tb


def rect(slide, x, y, w, h, fill=WHITE, line=BORDER, rounded=True, lw=0.75):
    shape = slide.shapes.add_shape(
        MSO_SHAPE.ROUNDED_RECTANGLE if rounded else MSO_SHAPE.RECTANGLE,
        Inches(x), Inches(y), Inches(w), Inches(h))
    shape.fill.solid()
    shape.fill.fore_color.rgb = fill
    if line is None:
        shape.line.fill.background()
    else:
        shape.line.color.rgb = line
        shape.line.width = Pt(lw)
    if rounded:
        try:
            shape.adjustments[0] = 0.06
        except Exception:
            pass
    return shape


def card(slide, title, body, x, y, w, h, accent=TEAL, fill=WHITE):
    rect(slide, x, y, w, h, fill=fill)
    bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(y + 0.14),
                                 Inches(0.06), Inches(h - 0.28))
    bar.fill.solid(); bar.fill.fore_color.rgb = accent; bar.line.fill.background()
    text(slide, title, x + 0.26, y + 0.16, w - 0.45, 0.4, 15, True, accent)
    text(slide, body, x + 0.26, y + 0.68, w - 0.5, h - 0.85, 11.5, False, INK, spacing=1.18)


def title(slide, t, kicker=None, source=None, page=None):
    if kicker:
        text(slide, kicker, 0.7, 0.30, 9, 0.28, 11, True, TEAL)
    text(slide, t, 0.7, 0.55, 11.9, 0.62, 25, True, INK)
    bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.7), Inches(1.26),
                                 Inches(1.1), Inches(0.045))
    bar.fill.solid(); bar.fill.fore_color.rgb = TEAL; bar.line.fill.background()
    if source:
        text(slide, "来源：" + source, 0.7, 7.12, 10.5, 0.24, 8.5, False, MUTED)
    if page:
        text(slide, str(page), 12.35, 7.12, 0.3, 0.24, 8.5, False, MUTED, PP_ALIGN.RIGHT)


def table(slide, data, x, y, w, h, widths, font=11, row_fills=None, header=True):
    rows, cols = len(data), len(data[0])
    shp = slide.shapes.add_table(rows, cols, Inches(x), Inches(y), Inches(w), Inches(h))
    tbl = shp.table
    for i, cw in enumerate(widths):
        tbl.columns[i].width = Inches(cw)
    for r in range(rows):
        for c in range(cols):
            cell = tbl.cell(r, c)
            cell.margin_left = Inches(0.07)
            cell.margin_right = Inches(0.05)
            cell.margin_top = Inches(0.02)
            cell.margin_bottom = Inches(0.02)
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            tf = cell.text_frame
            tf.word_wrap = True
            p = tf.paragraphs[0]
            p.alignment = PP_ALIGN.LEFT if c == 0 else PP_ALIGN.CENTER
            run = p.add_run()
            run.text = str(data[r][c])
            if r == 0 and header:
                style_run(run, font, True, WHITE)
                cell.fill.solid(); cell.fill.fore_color.rgb = INK
            else:
                style_run(run, font, False, INK)
                cell.fill.solid()
                if row_fills and r in row_fills:
                    cell.fill.fore_color.rgb = row_fills[r]
                else:
                    cell.fill.fore_color.rgb = BG if r % 2 == 0 else WHITE
    return tbl


def chevron(slide, s, x, y, w, h, fill=TEAL):
    shp = slide.shapes.add_shape(MSO_SHAPE.CHEVRON, Inches(x), Inches(y), Inches(w), Inches(h))
    shp.fill.solid(); shp.fill.fore_color.rgb = fill
    shp.line.color.rgb = WHITE; shp.line.width = Pt(1.2)
    tf = shp.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]; p.alignment = PP_ALIGN.CENTER
    r = p.add_run(); r.text = s
    style_run(r, 11.5, True, WHITE)
    return shp


def main():
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank = prs.slide_layouts[6]

    # ---------- 1 cover ----------
    s = prs.slides.add_slide(blank)
    bgc = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, prs.slide_width, prs.slide_height)
    bgc.fill.solid(); bgc.fill.fore_color.rgb = INK; bgc.line.fill.background()
    a = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.9), Inches(1.75), Inches(0.09), Inches(2.5))
    a.fill.solid(); a.fill.fore_color.rgb = TEAL; a.line.fill.background()
    text(s, "CLAMP 海南复算与 S25 复刻", 1.25, 1.72, 11.0, 1.0, 38, True, WHITE)
    text(s, "11 变量计算链 · 数值验证 · 逐位复刻与改进", 1.28, 2.85, 11.0, 0.5, 19, False,
         RGBColor(0xC9, 0xD6, 0xE3))
    text(s, "讲解：现在的复现步骤  ·  未来的改进方式", 1.28, 3.55, 11.0, 0.4, 14, False, ORANGE)
    text(s, "来源：海南样点_CLAMP气候参数计算详解.docx  ·  数值结果核查报告.md  ·  S25复刻记录.md",
         1.28, 6.55, 11.5, 0.3, 10, False, RGBColor(0x9F, 0xB3, 0xC8))
    text(s, "2026-12-10", 1.28, 6.9, 4.0, 0.3, 10, False, RGBColor(0x9F, 0xB3, 0xC8))

    # ---------- 2 one page ----------
    s = prs.slides.add_slide(blank)
    title(s, "一页看懂：方法、验证与复刻", "OVERVIEW", "三份文档", 2)
    card(s, "方法 · 详解文档",
         "6 个海南样点 × 11 项 CLAMP 变量。\n\n站点 4 像元双线性 → ERA-40 月直减率 → "
         "气压静力订正 → RH / SH / ENTHAL 月值汇总。", 0.7, 1.75, 3.85, 4.45, TEAL)
    rect(s, 0.7, 6.35, 11.9, 0.55, fill=BG)
    text(s, "一句话：方法与验证已闭环；复刻只差最后 0.1–0.5 °C 的输入差异。",
         0.95, 6.47, 11.4, 0.3, 12.5, True, INK)
    card(s, "验证 · 核查报告",
         "922 条公式逐条复演、855 个单元格 0 差异。\n\n独立重算最大差 2.8×10⁻¹⁴；"
         "ERA-40 原始输入 72 个值 ≤4.6×10⁻¹³；\n\nENTHAL 口径定案为 H2/10。",
         4.75, 1.75, 3.85, 4.45, GREEN)
    card(s, "复刻 · S25 记录",
         "378 站 11 变量追平官方 WorldClim2_GRIDMet。\n\n确认基座是 WorldClim 2.0；"
         "检出并修正两处块错位。\n\nMAT RMSE 0.70 °C、SH 0.20、ENTHAL 0.087。",
         8.8, 1.75, 3.85, 4.45, ORANGE)

    # ---------- 3 goal & data ----------
    s = prs.slides.add_slide(blank)
    title(s, "目标与数据：一条计算链，两种用法", "CONTEXT", "详解 §1；S25 记录 §2", 3)
    rich(s, [
        ("11 项变量：", "MAT、WMMT、CMMT、GROWSEAS、GSP、MMGSP、Three_WET、Three_DRY、RH、SH、ENTHAL"),
        ("海南 6 站：", "逐步复算，给出完整的中间值与年参数（详解文档）。"),
        ("S25 378 站：", "同一条链追平官方 WorldClim2_GRIDMet 表。"),
        ("共同点：", "同一套数据源、同一组公式；差别只在站点表与验证目标。"),
    ], 0.7, 1.7, 6.3, 4.9, 13.5, gap=14)
    data = [
        ["数据", "用途"],
        ["WorldClim 2.0 30″ tavg / prec / vapr", "站点气候基座"],
        ["WorldClim 2.1 30″ elev", "格点高程 h_grid"],
        ["ERA-40 d120001（925/850/700）", "月直减率 Γ"],
        ["ERA-40 d126002（LNSP / ZS）", "气压与模式高程"],
        ["plants 站点表", "坐标、海拔"],
        ["S25 mmc25（378 站）", "复刻目标"],
    ]
    table(s, data, 7.35, 1.75, 5.25, 4.2, [3.25, 2.0], font=10.5)

    # ---------- 4 step 1 ----------
    s = prs.slides.add_slide(blank)
    title(s, "步骤① 站点插值：4 像元双线性", "REPLICATION · STEP 1", "详解 §1、表 1", 4)
    card(s, "权重（像元中心 → 样点）",
         "w_NW = (1−u)(1−v)\nw_NE = u(1−v)\nw_SW = (1−u)v\nw_SE = uv\n\nu、v：样点自西向东、自北向南的相对距离；"
         "Tavg、Prec、Vapr、高程都用同一组权重。", 0.7, 1.7, 5.6, 4.3, TEAL)
    rect(s, 0.7, 6.3, 11.9, 0.55, fill=BG)
    text(s, "结果：Tavg / Vapr / 高程与工作簿逐位一致，是整条链的输入基准。",
         0.95, 6.42, 11.4, 0.3, 12, True, INK)
    rich(s, [
        ("网格：", "30″（1/120°），像元中心 0.008333° 间隔；瓦片 34（90–120°E，0–30°N）。"),
        ("算例（海南 1 号，1 月）：", "Tavg = 15.1414 °C，Vapr = 1.3558 kPa，格点高程 = 1057.16 m。"),
        ("关键点：", "格点高程由同一组 4 像元权重提取，同一站点 12 个月共用；站点海拔另取自站点表。"),
        ("为什么重要：", "这一步的 Tavg 与工作簿「逐月计算」F 列逐位一致，是整条链的输入基准。"),
    ], 6.7, 1.75, 5.9, 4.8, 13, gap=16)

    # ---------- 5 step 2 ----------
    s = prs.slides.add_slide(blank)
    title(s, "步骤② ERA-40 直减率与气温订正", "REPLICATION · STEP 2", "详解 §2、表 2–3", 5)
    labels = ["31 年同月", "925/850/700 三层", "最小二乘 T=a+bz", "Γ = −b"]
    for i, lab in enumerate(labels):
        chevron(s, lab, 0.7 + i * 3.05, 1.7, 2.9, 0.72, TEAL if i % 2 == 0 else ORANGE)
    card(s, "订正公式",
         "T_site(m) = T_grid(m) − Γ(m) · (h_site − h_grid) / 1000\n\n"
         "Γ 单位 °C/km，正值表示气温随海拔升高而下降。", 0.7, 2.85, 6.0, 2.0, TEAL)
    rich(s, [
        ("算例（海南 1 号，1 月）：", "Γ = 3.1437 °C/km，Δh = 85.84 m → 气温下调 0.2699 °C。"),
        ("策略对比：", "固定 6.5 K/km 的 MAT RMSE 0.58 °C；ERA-40 月 Γ 为 0.29 °C（6 站）。"),
        ("为什么保留月 Γ：", "热带直减率季节变化大；用月值比年值/固定值更贴近官方表。"),
    ], 7.0, 2.85, 5.6, 3.0, 13, gap=14)
    rect(s, 0.7, 6.3, 11.9, 0.55, fill=BG)
    text(s, "结论：ERA-40 月 Γ 是当前最优；下一步按 CLAMP 文档重网格到 0.5° 再试。",
         0.95, 6.42, 11.4, 0.3, 12, True, INK)

    # ---------- 6 step 3 ----------
    s = prs.slides.add_slide(blank)
    title(s, "步骤③ 气压订正与湿度", "REPLICATION · STEP 3", "详解 §3–4", 6)
    card(s, "从模式面到站点气压",
         "d126002 给出 ln(Pa) 与地表位势。\n\n"
         "e^ln(Pa) / 100 → hPa；31 年同月平均 → 双线性插值。\n\n"
         "再用静力方程订正到站点海拔：\nP_site = P_e · exp(−g·Δh / (R·T̄))，R = 287.05。",
         0.7, 1.65, 5.85, 4.55, TEAL)
    card(s, "RH 与 SH",
         "e_s = 6.112 · exp(17.67·T / (T + 243.5))\n\n"
         "e = min(10·Vapr, e_s)　（饱和约束）\n\n"
         "RH = 100·e / e_s\n\n"
         "SH = 622·e / (P − 0.378·e)　（g/kg）\n\n"
         "算例：海南 4 号 8 月 10×Vapr > e_s，取 e = e_s（25.4121）。",
         6.85, 1.65, 5.8, 4.55, ORANGE)
    rect(s, 0.7, 6.35, 11.9, 0.5, fill=BG)
    text(s, "注意：先封顶再算 RH / SH，饱和约束会改变 SH 的分子。",
         0.95, 6.46, 11.4, 0.3, 12, True, INK)

    # ---------- 7 step 4 ----------
    s = prs.slides.add_slide(blank)
    title(s, "步骤④ 从 12 个月汇总 11 项变量", "REPLICATION · STEP 4", "详解 §6；核查报告 §2.5", 7)
    rows = [
        ("MAT / WMMT / CMMT", "12 个月订正气温的均值 / 最大 / 最小"),
        ("GROWSEAS", "T ≥ 10 °C 的月数"),
        ("GSP", "生长季降水合计 ÷ 10（cm）"),
        ("MMGSP", "GSP ÷ GROWSEAS（月数为 0 时保护）"),
        ("Three_WET / DRY", "跨年 3 个月滑动窗口的最大 / 最小 ÷ 10"),
        ("ENTHAL", "H2/10；H2 = 274.72806 + 1.000483·MAT + 3.674194·SH + 0.00348357·MAT·SH"),
    ]
    y = 1.75
    for lab, body in rows:
        rect(s, 0.7, y, 11.9, 0.72, fill=BG if rows.index((lab, body)) % 2 == 0 else WHITE,
             line=BORDER)
        text(s, lab, 0.95, y + 0.2, 2.9, 0.35, 12.5, True, TEAL)
        text(s, body, 3.85, y + 0.2, 8.5, 0.35, 12.5, False, INK)
        y += 0.78

    # ---------- 8 verification ----------
    s = prs.slides.add_slide(blank)
    title(s, "验证：计算链本身没有算错", "VALIDATION", "核查报告 §0", 8)
    stats = [
        ("922 / 855 / 0", "公式条数 / 比对单元格 / 差异", GREEN),
        ("2.8×10⁻¹⁴", "独立重算与工作簿的最大差", GREEN),
        ("≤4.6×10⁻¹³", "72 个 ERA-40 原始输入值", GREEN),
        ("0.012 kJ/kg", "H2/10 对官方 144 站的最大差", GREEN),
    ]
    for i, (big, sub, col) in enumerate(stats):
        x = 0.7 + i * 3.05
        rect(s, x, 1.7, 2.85, 2.35, fill=WHITE)
        text(s, big, x + 0.22, 1.95, 2.5, 0.6, 22, True, col)
        text(s, sub, x + 0.22, 2.75, 2.5, 1.1, 11, False, INK)
    rect(s, 0.7, 4.45, 11.9, 1.1, fill=GREEN_BG, line=GREEN_BG)
    text(s, "结论：公式链、原始输入、参考表都可复现；ENTHAL 口径已定案为 H2/10。",
         0.95, 4.75, 11.4, 0.5, 14.5, True, GREEN)
    rich(s, [
        ("核对方式：", "公式逐条复演 + 独立 numpy 重算 + 自写 GRIB1 解码器 + 官方 144 站校准文件。"),
        ("文档一致性：", "276 个数值中 275 个一致；1 处舍入笔误（35.75 → 35.74）。"),
    ], 0.7, 5.75, 11.9, 1.1, 12, gap=8)

    # ---------- 9 S25 version & shifts ----------
    s = prs.slides.add_slide(blank)
    title(s, "S25 复刻：先定版本，再校错位", "REPLICATION · S25", "S25 记录 §4.5、§4.6", 9)
    text(s, "版本判定（海南 6 站）", 0.7, 1.6, 5.0, 0.35, 13, True, TEAL)
    data = [
        ["", "WorldClim 2.0", "WorldClim 2.1"],
        ["偏差", "+0.068", "+0.223"],
        ["RMSE", "0.169", "0.287"],
        ["≤0.07 °C", "5 / 6 站", "0 / 6 站"],
    ]
    table(s, data, 0.7, 2.0, 5.2, 1.9, [1.6, 1.8, 1.8], font=11,
          row_fills={2: GREEN_BG})
    text(s, "结论：S25 的基座是 WorldClim 2.0，不是 2.1。", 0.7, 4.1, 5.4, 0.35, 12, True, GREEN)
    text(s, "两处块错位（自动检测）", 6.4, 1.6, 6.2, 0.35, 13, True, TEAL)
    rich(s, [
        ("行 102–107（Hainan 块）：", "shift 1，代价 33.6 → 1.1"),
        ("行 203–205：", "shift 2（Namarikawa / Namtsyr / Napo），代价 111.3 → 1.5"),
    ], 6.4, 2.0, 6.2, 1.4, 12, gap=10)
    rect(s, 6.4, 3.35, 6.2, 2.0, fill=BG)
    text(s, "修正收益", 6.65, 3.5, 5.6, 0.3, 12, True, INK)
    text(s, "MAT 1.95 → 0.70 °C\nCMMT 3.39 → 0.92 °C\nSH 0.64 → 0.20 g/kg\nENTHAL 0.52 → 0.087（H2/10）",
         6.65, 3.85, 5.7, 1.4, 12.5, False, INK, spacing=1.35)
    rect(s, 0.7, 5.85, 11.9, 0.55, fill=BG)
    text(s, "做法：版本与错位先校正；否则残差会被错位放大 2–3 倍。",
         0.95, 5.97, 11.4, 0.3, 12, True, INK)

    # ---------- 10 results table ----------
    s = prs.slides.add_slide(blank)
    title(s, "全 378 站的结果：11 项变量一次看", "RESULTS", "S25 记录 §4.6", 10)
    data = [
        ["变量", "偏差", "RMSE", "|d| < 0.5", "|d| < 1"],
        ["MAT", "+0.000", "0.702", "87%", "93%"],
        ["WMMT", "−0.034", "0.953", "77%", "85%"],
        ["CMMT", "−0.006", "0.921", "80%", "91%"],
        ["GROWSEAS", "−0.015", "0.574", "78%", "95%"],
        ["GSP", "−0.240", "8.000", "36%", "46%"],
        ["MMGSP", "−0.016", "0.661", "81%", "94%"],
        ["Three_WET", "−0.117", "2.297", "87%", "92%"],
        ["Three_DRY", "+0.054", "0.872", "95%", "98%"],
        ["RH", "−0.740", "4.318", "38%", "60%"],
        ["SH", "+0.052", "0.202", "96%", "99%"],
        ["ENTHAL", "+0.020", "0.087", "99%", "100%"],
    ]
    table(s, data, 0.7, 1.65, 11.9, 4.55, [3.0, 2.2, 2.2, 2.25, 2.25], font=11.5,
          row_fills={5: AMBER_BG, 9: AMBER_BG, 10: GREEN_BG, 11: GREEN_BG})
    text(s, "绿：已达 95%+；橙：当前短板（GSP 像元差异、RH 月温敏感）。",
         0.7, 6.45, 11.9, 0.3, 11, False, MUTED)

    # ---------- 11 chart ----------
    s = prs.slides.add_slide(blank)
    title(s, "匹配率：SH / ENTHAL / MAT 是强项，GSP / RH 是短板", "RESULTS", "S25 记录 §4.6", 11)
    cats = ["MAT", "WMMT", "CMMT", "GROWSEAS", "GSP", "MMGSP",
            "Three_WET", "Three_DRY", "RH", "SH", "ENTHAL"]
    vals = [87, 77, 80, 78, 36, 81, 87, 95, 38, 96, 99]
    cd = CategoryChartData()
    cd.categories = list(reversed(cats))
    cd.add_series("|d| < 0.5 的站占比", list(reversed(vals)))
    gf = s.shapes.add_chart(XL_CHART_TYPE.BAR_CLUSTERED, Inches(0.7), Inches(1.6),
                            Inches(8.0), Inches(5.1), cd)
    ch = gf.chart
    ch.has_legend = False
    ch.font.size = Pt(10.5)
    ch.font.name = FONT
    plot = ch.plots[0]
    plot.gap_width = 45
    ser = plot.series[0]
    ser.format.fill.solid(); ser.format.fill.fore_color.rgb = TEAL
    plot.has_data_labels = True
    plot.data_labels.font.size = Pt(10)
    plot.data_labels.number_format = '0"%"'
    plot.data_labels.number_format_is_linked = False
    va = ch.value_axis
    va.minimum_scale = 0
    va.maximum_scale = 100
    va.major_unit = 20
    va.has_major_gridlines = True
    va.tick_labels.font.size = Pt(10)
    ch.category_axis.tick_labels.font.size = Pt(10.5)
    card(s, "读图",
         "MAT 87%、SH 96%、ENTHAL 99% 的站已进入显示精度；\n\n"
         "GSP 36%、RH 38% 是当前两块短板：\n\n"
         "· GSP：相邻 1 km 像元的降水差（±9%）；\n"
         "· RH：对逐月温度序列敏感。", 8.95, 1.7, 3.7, 4.9, ORANGE)

    # ---------- 12 limitations ----------
    s = prs.slides.add_slide(blank)
    title(s, "当前限制：三块数据级差异 + 一条数据边界", "LIMITS", "S25 记录 §4.7–4.8", 12)
    card(s, "GSP：±9% 的像元差",
         "比值中位数 1.000，10–90 分位 0.914–1.087；Hainan 5/6 站已逐位一致（0.001 cm），"
         "证明方法正确，差在站点像元。", 0.7, 1.7, 5.85, 2.25, AMBER)
    card(s, "RH：月温敏感",
         "MAT 误差 <0.3 °C 的 296 站里，RH 也只有 45% 站 <0.5；试过格点 T、冰面饱和、"
         "年均比、固定 Γ、Tetens，最好 43%。", 6.85, 1.7, 5.8, 2.25, AMBER)
    card(s, "海岸 / 海洋像元",
         "5 个站点的 4 像元含海面 0 值，需陆地掩膜或最近有效像元"
         "（如 Guanica、Empalme、Cabo San Lucas）。", 0.7, 4.25, 5.85, 2.25, RED)
    card(s, "数据边界",
         "CLAMP 官网的 Global378 scoresheets 与 CLAMP_score_sheets 全部 404；mmc25 只有年值。\n"
         "逐位复刻缺逐站坐标与逐月中间值。", 6.85, 4.25, 5.8, 2.25, RED)

    # ---------- 13 improvements ----------
    s = prs.slides.add_slide(blank)
    title(s, "未来改进：数据、方法、工程三条线", "IMPROVEMENTS", "S25 记录 §10、§6", 13)
    card(s, "数据",
         "① 取得 CLAMP 的逐站坐标/高程表；\n"
         "② 取得逐月中间值或分析代码；\n"
         "③ 用 144 个官方站做联合拟合，反推 Γ/高程的联合参数。\n\n"
         "优先解决 GSP 与 RH 的输入差异。", 0.7, 1.75, 3.85, 4.35, TEAL)
    card(s, "方法",
         "① RH：换饱和水汽压公式/月温序列；\n"
         "② GSP：试最近像元 + 陆地掩膜；\n"
         "③ Γ：按 CLAMP 文档重网格到 0.5°；\n"
         "④ 经验温度式：b=0.0771、a=0.03535、c=1.4100，MAT RMSE 0.369 °C。",
         4.75, 1.75, 3.85, 4.35, ORANGE)
    card(s, "工程",
         "① 把脚本收进 s25_pipeline/，一条命令跑完；\n"
         "② 加回归测试：Hainan 6 站逐位断言；\n"
         "③ 结果 CSV + 报告自动生成；\n"
         "④ 数据版本与下载校验和入库。", 8.8, 1.75, 3.85, 4.35, GREEN)
    rect(s, 0.7, 6.3, 11.9, 0.55, fill=BG)
    text(s, "优先级：数据 > 方法 > 工程；数据到位后 GSP / RH 可一并收敛。",
         0.95, 6.42, 11.4, 0.3, 12, True, INK)

    # ---------- 14 roadmap ----------
    s = prs.slides.add_slide(blank)
    title(s, "路线图：先拿数据，再补方法，最后封装", "ROADMAP", "综合三份文档", 14)
    steps = [
        ("P0 · 现在", "拿到 CLAMP 站点坐标与逐月中间值；锁定 GSP/RH 的输入差异。", TEAL),
        ("P1 · 下一步", "修 RH 公式与 GSP 像元规则；海岸点加陆地掩膜；Γ 重网格到 0.5°。", ORANGE),
        ("P2 · 收尾", "脚本化 + CI + 报告自动生成；把复刻结果固化为可复现交付物。", GREEN),
    ]
    for i, (t, b, col) in enumerate(steps):
        x = 0.7 + i * 4.1
        rect(s, x, 1.75, 3.8, 3.1, fill=WHITE)
        bar = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(1.75),
                                 Inches(3.8), Inches(0.08))
        bar.fill.solid(); bar.fill.fore_color.rgb = col; bar.line.fill.background()
        text(s, t, x + 0.25, 2.0, 3.3, 0.4, 15, True, col)
        text(s, b, x + 0.25, 2.55, 3.3, 1.6, 11.5, False, INK, spacing=1.3)
        text(s, "验收：" + ("拿到 378 站坐标与 12 个月中间值。" if i == 0 else
                            "RH / GSP 的 <0.5 比例明显提升。" if i == 1 else
                            "一条命令复跑全部结果。"), x + 0.25, 4.15, 3.3, 0.5, 10.5, False, MUTED)
    rect(s, 0.7, 5.25, 11.9, 1.35, fill=INK, line=INK)
    text(s, "一句话：方法级复刻已完成（MAT 0.70 °C、SH 0.20、ENTHAL 0.087）；"
            "逐位级复刻只差 CLAMP 未公开的逐站坐标与逐月中间值。",
         0.95, 5.55, 11.4, 0.8, 13.5, True, WHITE)

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    prs.save(OUT)
    print("saved", OUT, "slides", len(prs.slides))


if __name__ == "__main__":
    main()
