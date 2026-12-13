# -*- coding: utf-8 -*-
"""按 2026-12-08 定案口径重写详解文档：§4.3 K 基准、§7.1 整节、下限段、表格。"""
import sys
sys.path.insert(0, r"work/pyshim")
import docx

F = r"outputs/clamp_hainan/海南样点_CLAMP气候参数计算详解.docx"
d = docx.Document(F)
M = '{http://schemas.openxmlformats.org/officeDocument/2006/math}t'

def set_math(p, text):
    ts = p._p.findall('.//' + M)
    assert ts, "no m:t found"
    ts[0].text = text
    for extra in ts[1:]:
        extra.text = ''

def set_text(p, text):
    runs = p.runs
    assert runs, "no runs"
    runs[0].text = text
    for r in runs[1:]:
        r._r.getparent().remove(r._r)

ps = d.paragraphs

# ---- §4.3 ----
set_text(ps[52], "4.3　计算以 0 K 为基准的湿焓（绝对焓）")
set_math(ps[53], "H = [1.004 × (1 − q) + 4.19 × q] × (T + 273.15) + (2501 − 2.33 × T) × q，q = SH / 1000")
set_math(ps[54], "H = 297.92674 + 23.52577 = 321.45251 kJ/kg")
set_text(ps[55], "这两个加项已分别代入一月的订正气温和比湿，逐月完成后对月 H 求年平均，得站点的年湿焓；与官方 ENTHAL 对照的口径见第 7.1 节。")
set_text(ps[56], "饱和约束的实际例子是海南岛 4 号 8 月。10 × Vapr = 25.641999 hPa，高于 eₛ = 25.412062 hPa。计算采用 e = 25.412062 hPa，RH = 100%，该 e 同时用于 SH 和月 H。4 号 9 月同样触发约束：10 × Vapr = 24.181561 hPa > eₛ = 24.010856 hPa，取 e = 24.010856 hPa。")

# ---- 下限论证段（§7 末尾） ----
set_text(ps[79], "2026-12-03 时曾以 0 °C 基准的月均值公式给出湿焓下限，怀疑原表口径不明。2026-12-08 经官方 144 站校准文件与两套参考表交叉核实，口径已定案（第 7.1 节），此处更新核对结论。")
set_math(ps[80], "ENTHAL = H2 / 10，H2 = 274.72806 + 1.000483 × MAT + 3.674194 × SH + 0.00348357 × MAT × SH")
set_text(ps[81], "按定案口径复核：气象站表五个 ENTHAL（34.5740–35.7426 kJ/kg）与各行自身 MAT、SH 代入 H2/10 的结果逐一吻合，差 −0.0010 ~ −0.0089 kJ/kg，仅末位舍入；更正表 HiResGRIDMet 六个值（350.52–359.15 kJ/kg）等于各行 MAT、SH 的 H2 漏除 10，差 −0.007 ~ −0.035 kJ/kg。原表湿焓并非按第 4.3 节的月均值 K 基准式得出，而是以年度 MAT、SH 直接代入拟合式 H2 再除以 10。")

# ---- §7.1 整节 ----
set_text(ps[83], "7.1　湿焓定义与原始计算口径的核实结论（2026-12-08 定稿）")
# P84 文献原始定义保留不动
set_text(ps[85], "CLAMP 业务数据集的口径（定案）。官方 MET3BR/GRIDMet 校准文件（WorldClim2 与 CRU2160 两套，各 144 站）的 ENTHAL 精确等于 H2/10：H2 = 274.72806 + 1.000483·MAT + 3.674194·SH + 0.00348357·MAT·SH（MAT 单位 °C，SH 单位 g/kg），是 Yang 对 K 基准月湿焓的全局拟合式，常数项 274.728 即 c′p × 273.15 的 K 基准平移。两套校准文件的复现残差 bias ≤ 0.001、max|d| ≤ 0.012 kJ/kg。已发表应用与此一致：Demers-Potvin & Larsson（2019）报告同一地点 GRIDMet 焓 32.1 kJ/kg（MAT 15.1 °C、SH 8.5 g/kg），按 H2/10 复算为 32.15 kJ/kg。0 °C 基准与 K 基准相差约 c′p × 273.15 ≈ 275–280 kJ/kg，两基准不得混用比较。")
set_text(ps[86], "本次复算公式的约定。月湿焓采用 K 基准 Forest 原式 H = [1.004(1−q) + 4.19q](T + 273.15) + (2501 − 2.33T)q（q = SH/1000，SH 单位 g/kg，T 单位 °C），即每 kg 湿空气混合物的绝对焓。年值报告两个口径：月 H 的 12 个月平均（站点 1 为 342.3881 kJ/kg），以及与官方对照的 H2/10（站点 1 为 34.7848 kJ/kg）。早先版本使用的 0 °C 基准式 H₀ = 1.004T + 2.501SH + 0.000842T·SH 与 K 基准仅差常数平移，不影响任何差值结论；2026-12-08 起文档与工作簿统一改用 K 基准。")
set_text(ps[87], "两组参考值的核实结论（更新）。气象站表五个 ENTHAL（34.5740–35.7426 kJ/kg）按各行自身 MAT、SH 代入 H2/10 精确复现，差 −0.0010 ~ −0.0089 kJ/kg，仅末位舍入（旧文写的 35.75 系 35.7426 的进位误写，应为 35.74）。更正表 HiResGRIDMet 六个值（350.52–359.15 kJ/kg）等于各行 MAT、SH 的 H2、漏除了 10，差 −0.007 ~ −0.035 kJ/kg；同一批 MAT、SH 按 Forest 原式（年均值直接代入月式）为 345.0–352.9 kJ/kg，H2 拟合式高 5.5–6.3 kJ/kg，该差含拟合系统差与月平均非线性两部分。由于官方 144 站校准文件精确服从 H2/10（max|d| ≤ 0.012），业务口径以 H2 为准。旧文「两组参考值口径无法还原、不列为验证目标」的结论作废——两套参考值现在都可以作为验证目标，且全部通过。")
set_text(ps[88], "对古高度计算的影响。只要全链路使用同一口径（本文统一为 K 基准月式，年值对照用官方 H2/10），焓基准与拟合式选择在两样点作差时相互消去，不影响 ΔZ 的结论。")

# ---- P92 同步 ----
set_text(ps[92], "对本复算的影响：参考表中降水、湿焓等「与气象站表核对」的差值，均需在理解行序错位的前提下解读；第 7.1 节两组参考湿焓的口径现已查明（气象站表 = H2/10，更正表 = H2 漏除 10），与行序错位结论互不冲突——错位由降水与气温列的配对证据独立支持。")

# ---- 表 6（T5）：H₀ 列 → K 基准月 H ----
t5 = d.tables[5]
hdr = t5.rows[0].cells[7].paragraphs[0].runs[0]
hdr.text = "月 H\n(K 基准, kJ/kg)"
month_H = ["321.4525","324.5988","332.8359","343.9882","354.3928","358.6991",
           "360.0613","359.0929","354.2510","344.0888","332.3050","322.8908"]
for i, v in enumerate(month_H):
    cell = t5.rows[i+1].cells[7]
    cell.paragraphs[0].runs[0].text = v

# ---- 表 7（T6）ENTHAL 行 ----
t6 = d.tables[6]
t6.rows[11].cells[1].paragraphs[0].runs[0].text = "官方口径 H2/10：H2 = 274.72806 + 1.000483×MAT + 3.674194×SH + 0.00348357×MAT×SH，再除以 10"
t6.rows[11].cells[2].paragraphs[0].runs[0].text = "34.7848 kJ/kg（月 H 年均 342.3881）"

# ---- 表 9（T8）ENTHAL 列 ----
t8 = d.tables[8]
enthal = ["34.7848","34.8376","35.2552","34.8380","35.6402","35.7477"]
for i, v in enumerate(enthal):
    t8.rows[i+1].cells[5].paragraphs[0].runs[0].text = v

d.save(F)
print("saved:", F)
