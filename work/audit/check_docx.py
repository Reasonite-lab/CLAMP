# -*- coding: utf-8 -*-
"""E. Cross-check every number in the docx tables and the key text claims
against the workbook / decoded inputs.
"""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import DOCX, OUTDIR, V1, SITES, load, num, monthly_inputs
import docx

G = 9.80665
NUM = re.compile(r"[-+]?\d+(?:\.\d+)?")


def nums(text):
    return [float(x) for x in NUM.findall(text.replace(",", ""))]


def close_disp(actual, shown):
    """compare a displayed value with its displayed precision"""
    s = f"{shown}"
    dec = len(s.split(".")[1]) if "." in s else 0
    tol = 0.51 * 10 ** (-dec)
    return abs(actual - shown) <= tol + 1e-12


def main():
    d = docx.Document(DOCX)
    wb, _ = load(V1)
    ws = wb["逐月计算"]
    cmp_ws = wb["试算对照"]
    ref = wb["参考数据"]
    bad = []
    checked = 0

    def chk(label, actual, shown):
        nonlocal checked
        checked += 1
        if not close_disp(actual, shown):
            bad.append((label, actual, shown))

    t = d.tables

    # ---- Table 1: WorldClim 30" arithmetic ----
    w = [float(c.text) for c in t[0].rows[1].cells[3:4]]  # only first row has one weight
    weights = []
    precs = []
    for row in t[0].rows[1:]:
        cells = [c.text.strip() for c in row.cells]
        weights.append(float(cells[3]))
        precs.append(float(cells[4]))
    chk("表1 权重和", sum(weights), 1.000000)
    chk("表1 加权降水", sum(a * b for a, b in zip(weights, precs)), 23.9076)
    # u, v from coordinates
    lat, lon = 18.742, 108.838
    res = 30 / 3600
    latN = (-(-lat // res)) * res - res / 2
    lonW = (lon // res) * res + res / 2
    chk("表1 u", (lon - lonW) / res, 0.06)
    chk("表1 v", (latN - lat) / res, 0.46)

    # ---- Table 3 / 4 arithmetic ----
    g = [2.96662034, 3.16644894, 3.27945652, 3.15508634]
    gw = [float(c.text) for c in [t[2].rows[i].cells[3] for i in range(1, 5)]]
    chk("表3 权重和", sum(gw), 1.0)
    chk("表3 加权Γ", sum(a * b for a, b in zip(gw, g)), 3.1436769)

    pw = [float(t[3].rows[i].cells[2].text) for i in range(1, 5)]
    pv = [float(t[3].rows[i].cells[3].text) for i in range(1, 5)]
    hv = [float(t[3].rows[i].cells[4].text) for i in range(1, 5)]
    chk("表4 权重和", sum(pw), 1.0)
    chk("表4 加权P", sum(a * b for a, b in zip(pw, pv)), 1013.686263)
    chk("表4 加权H", sum(a * b for a, b in zip(pw, hv)), 31.933299)

    # ---- Table 5: 逐月计算 F/G/H/I/R/S rows 7..18 ----
    for k in range(12):
        row = t[4].rows[k + 1].cells
        vals = [float(row[i].text) for i in range(1, 7)]
        r = 7 + k
        cols = [6, 7, 8, 9, 18, 19]   # F,G,H,I,R,S
        for j, c in enumerate(cols):
            chk(f"表5 行{k+1} 列{j+1}", num(ws.cell(row=r, column=c).value), vals[j])

    # ---- Table 6: K,J,L,M,N,O,P,Q ----
    for k in range(12):
        row = t[5].rows[k + 1].cells
        vals = [float(row[i].text) for i in range(1, 9)]
        r = 7 + k
        cols = [11, 10, 12, 13, 14, 15, 16, 17]
        for j, c in enumerate(cols):
            chk(f"表6 行{k+1} 列{j+1}", num(ws.cell(row=r, column=c).value), vals[j])

    # ---- Table 7: aggregates of site 1 ----
    labels = ["MAT", "WMMT", "CMMT", "GROWSEAS", "GSP", "MMGSP", "Three_WET",
              "Three_DRY", "RH", "SH", "ENTHAL"]
    for i, lab in enumerate(labels):
        cell = t[6].rows[i + 1].cells[2].text
        v = nums(cell)[0]
        act = num(cmp_ws.cell(row=7, column=8 + i).value)
        chk(f"表7 {lab}", act, v)
    # sums quoted in the 计算依据 column
    rows = monthly_inputs(ws, 0)
    T = [num(ws.cell(row=r["row"], column=11).value) for r in rows]
    P = [num(r["prec"]) for r in rows]
    RH = [num(ws.cell(row=r["row"], column=14).value) for r in rows]
    SH = [num(ws.cell(row=r["row"], column=15).value) for r in rows]
    H0 = [num(ws.cell(row=r["row"], column=16).value) for r in rows]
    Q3 = [num(ws.cell(row=r["row"], column=17).value) for r in rows]
    chk("正文 238.135400", sum(T), 238.135400)
    chk("正文 1577.22760", sum(P), 1577.22760)
    chk("正文 801.46920", max(Q3) * 10, 801.46920)
    chk("正文 78.76760", min(Q3) * 10, 78.76760)
    chk("正文 1015.427545", sum(RH), 1015.427545)
    chk("正文 170.753705", sum(SH), 170.753705)
    chk("正文 669.097539", sum(H0), 669.097539)

    # ---- Table 8 / 9 ----
    for i in range(6):
        row = t[7].rows[i + 1].cells
        code = int(row[0].text)
        act_code = cmp_ws.cell(row=7 + i, column=3).value
        chk(f"表8 编号{i+1}", act_code, code)
        for j in range(6):
            chk(f"表8 行{i+1} 列{j+2}", num(cmp_ws.cell(row=7 + i, column=8 + j).value),
                float(row[j + 1].text))
        row9 = t[8].rows[i + 1].cells
        for j in range(5):
            chk(f"表9 行{i+1} 列{j+2}", num(cmp_ws.cell(row=7 + i, column=14 + j).value),
                float(row9[j + 1].text))

    # ---- text claims ----
    D = num(ws.cell(row=7, column=4).value) - num(ws.cell(row=7, column=5).value)
    chk("正文 85.84 m", D, 85.84)
    chk("正文 0.26985 °C", num(ws.cell(row=7, column=9).value) * D / 1000, 0.26985)
    sat = num(ws.cell(row=50, column=13).value)
    chk("正文 e=25.412062", sat, 25.412062)
    chk("正文 10*Vapr=25.641999", 10 * num(ws.cell(row=50, column=8).value), 25.641999)
    lo = 1.004 * num(ref.cell(row=7, column=7).value) + 2.501 * num(ref.cell(row=7, column=16).value) \
        + 0.000842 * num(ref.cell(row=7, column=9).value) * num(ref.cell(row=7, column=16).value)
    chk("正文 56.3693", lo, 56.3693)
    vals = [num(ref.cell(row=7 + i, column=17).value) for i in range(5)]
    chk("正文 34.57 (下限)", min(vals), 34.57)
    chk("正文 35.75 (上限)", max(vals), 35.75)
    hv = [num(ref.cell(row=17 + i, column=17).value) for i in range(6)]
    chk("正文 350.52", min(hv), 350.52)
    chk("正文 359.15", max(hv), 359.15)

    print(f"[E] docx numbers checked = {checked}, mismatches = {len(bad)}")
    for b in bad:
        print("   DIFF", b)
    # remaining paragraphs mention a few numbers we have not parsed; list for manual review
    print("\nParagraphs with numbers (for manual cross-check):")
    for p in d.paragraphs:
        if re.search(r"\d", p.text) and len(p.text) < 300:
            print("  -", p.text)


if __name__ == "__main__":
    main()
