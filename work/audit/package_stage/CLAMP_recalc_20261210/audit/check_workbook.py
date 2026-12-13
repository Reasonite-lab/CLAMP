# -*- coding: utf-8 -*-
"""A. Re-emulate every workbook formula from its own inputs and compare to the
Excel-cached values of v1.  Also checks v1 vs v2 and the reference-data logic.
"""
import os
import math
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import (V1, V2, STATION, AUDIT_DIR, SITES, COL, load, num,
                    monthly_inputs, monthly_outputs, agg_values, Cmp)

G = 9.80665
RD = 287.05
T0 = 273.15


def fnum(x):
    return x if isinstance(x, (int, float)) else None


def emulate_month_block(rows):
    """rows: list of 12 input dicts -> list of computed dicts (J..Q)."""
    out = []
    for d in rows:
        D, E, F, Hv, I, R, S = (num(d[k]) for k in ("alt", "gralt", "tavg", "vapr", "gamma", "pe", "he"))
        K = F - I * (D - E) / 1000.0
        es = 6.112 * math.exp(17.67 * K / (K + 243.5))
        M = min(10.0 * Hv, es) if Hv >= 0 else None
        RH = 100.0 * M / es
        P = R * math.exp(-G * (D - S) / (RD * (K + T0 + I * (D - S) / 2000.0)))
        SH = 622.0 * M / (P - 0.378 * M) if P > M else None
        H0 = 1.004 * K + 2.501 * SH + 0.000842 * K * SH
        out.append(dict(p=P, tcorr=K, es=es, e=M, rh=RH, sh=SH, h0=H0))
    # rolling 3-month precipitation (wrap allowed)
    g = [num(d["prec"]) for d in rows]
    for m in range(12):
        out[m]["q3"] = (g[m] + g[(m + 1) % 12] + g[(m + 2) % 12]) / 10.0
    return out


def emulate_aggregate(month, Tcol, Pcol):
    """Tcol: per-month temperature, Pcol: per-month precipitation."""
    mat = sum(Tcol) / 12.0
    wmmt = max(Tcol)
    cmmt = min(Tcol)
    grow = sum(1 for t in Tcol if t >= 10)
    gsp = sum(p for t, p in zip(Tcol, Pcol) if t >= 10) / 10.0
    mmgsp = gsp / grow if grow > 0 else ""
    q3 = [x["q3"] for x in month]
    wet = max(q3)
    dry = min(q3)
    rh = sum(x["rh"] for x in month) / 12.0
    sh = sum(x["sh"] for x in month) / 12.0
    ent = sum(x["h0"] for x in month) / 12.0
    return dict(mat=mat, wmmt=wmmt, cmmt=cmmt, growseas=grow, gsp=gsp,
                mmgsp=mmgsp, wet=wet, dry=dry, rh=rh, sh=sh, enthal=ent)


def main():
    wb1v, wb1f = load(V1)
    wb2v, wb2f = load(V2)
    cmp = Cmp()

    # ---------- 1. v1 vs v2 formula identity ----------
    nformula = 0
    formula_diff = 0
    for name in wb1f.sheetnames:
        a, b = wb1f[name], wb2f[name]
        for row in a.iter_rows():
            for c in row:
                if isinstance(c.value, str) and c.value.startswith("="):
                    nformula += 1
                    if b[c.coordinate].value != c.value:
                        formula_diff += 1
    print(f"[v1/v2] formulas={nformula} formula_text_diffs={formula_diff}")
    cached = 0
    for name in wb2f.sheetnames:
        for row in wb2f[name].iter_rows():
            for c in row:
                if isinstance(c.value, str) and c.value.startswith("="):
                    if wb2v[name][c.coordinate].value is not None:
                        cached += 1
    print(f"[v2] formulas_with_cached_value={cached}/{nformula}")

    # static / numeric cell differences between v1 and v2 (excluding formulas)
    ndiff = 0
    worst = 0.0
    for name in wb1v.sheetnames:
        for row in wb1v[name].iter_rows():
            for c in row:
                v1 = c.value
                v2 = wb2v[name][c.coordinate].value
                if isinstance(v1, (int, float)) and isinstance(v2, (int, float)):
                    if v1 != v2:
                        ndiff += 1
                        if v2 != 0:
                            worst = max(worst, abs(v1 - v2) / max(abs(v2), 1e-300))
    print(f"[v1/v2] numeric_cells={ndiff} max_rel_diff={worst:.2e}")

    # ---------- 2. monthly formula emulation vs v1 cache ----------
    ws1 = wb1v["逐月计算"]
    for si in range(6):
        rows = monthly_inputs(ws1, si)
        comp = emulate_month_block(rows)
        cached_rows = monthly_outputs(ws1, si)
        for m in range(12):
            r = rows[m]["row"]
            for key, col in (("p", "J"), ("tcorr", "K"), ("es", "L"), ("e", "M"),
                             ("rh", "N"), ("sh", "O"), ("h0", "P"), ("q3", "Q")):
                cmp.add("逐月计算", f"{col}{r}", comp[m][key], cached_rows[m][key])

    # ---------- 3. 试算对照 aggregates ----------
    ws1 = wb1v
    for si in range(6):
        mrows = monthly_inputs(ws1["逐月计算"], si)
        comp = emulate_month_block(mrows)
        Tcol = [x["tcorr"] for x in comp]
        Pcol = [num(d["prec"]) for d in mrows]
        a = emulate_aggregate(comp, Tcol, Pcol)
        row = 7 + si
        cached = agg_values(ws1["试算对照"], row)
        for key in ("mat", "wmmt", "cmmt", "growseas", "gsp", "mmgsp", "wet",
                    "dry", "rh", "sh", "enthal"):
            cmp.add("试算对照(ERA)", f"{dict(mat='H',wmmt='I',cmmt='J',growseas='K',gsp='L',mmgsp='M',wet='N',dry='O',rh='P',sh='Q',enthal='R')[key]}{row}",
                    cached[key], a[key])

        # WorldClim baseline block (uses Tavg F and Prec G)
        Tavg = [num(d["tavg"]) for d in mrows]
        a2 = emulate_aggregate(comp, Tavg, Pcol)
        crow = 16 + si
        cached2 = agg_values(ws1["试算对照"], crow)
        for key in ("mat", "wmmt", "cmmt", "growseas", "gsp", "mmgsp", "wet",
                    "dry"):
            cmp.add("试算对照(WorldClim)", f"{dict(mat='H',wmmt='I',cmmt='J',growseas='K',gsp='L',mmgsp='M',wet='N',dry='O')[key]}{crow}",
                    cached2[key], a2[key])

    # ---------- 4. 参考数据 bounds ----------
    ref = wb1v["参考数据"]
    for i in range(5):
        r = 7 + i
        MAT = num(ref.cell(row=r, column=7).value)
        WMMT = num(ref.cell(row=r, column=8).value)
        CMMT = num(ref.cell(row=r, column=9).value)
        SH = num(ref.cell(row=r, column=16).value)
        lo = 1.004 * MAT + 2.501 * SH + 0.000842 * CMMT * SH
        hi = 1.004 * MAT + 2.501 * SH + 0.000842 * WMMT * SH
        cmp.add("参考数据", f"R{r}", ref.cell(row=r, column=18).value, lo)
        cmp.add("参考数据", f"S{r}", ref.cell(row=r, column=19).value, hi)
    # diff table rows 25-29: 试算对照 col 8..18 minus 参考数据 col 7..17
    for i in range(5):
        r = 25 + i
        src = 7 + i
        for col in range(8, 19):
            a = num(wb1v["试算对照"].cell(row=src, column=col).value)
            b = num(ref.cell(row=src, column=col - 1).value)
            exp = None if (a is None or b is None) else a - b
            cmp.add("试算对照(差值)", f"{openpyxl_col(col)}{r}", exp,
                    num(wb1v["试算对照"].cell(row=r, column=col).value))
    # row-shift table D..I rows 30-34
    for i in range(5):
        r = 30 + i
        src = 7 + i
        cols = [(4, "L"), (5, "M"), (6, "N"), (7, "O")]
        for dst, sc in cols:
            v = num(wb1v["试算对照"].cell(row=src + 1, column={"L": 12, "M": 13, "N": 14, "O": 15}[sc]).value) - \
                num(ref.cell(row=src, column={"L": 11, "M": 12, "N": 13, "O": 14}[sc]).value)
            cmp.add("行序核对", f"{chr(64+dst)}{r}", v,
                    num(ref.cell(row=r, column=dst).value))
        h = max(abs(num(ref.cell(row=r, column=c).value) or 0) for c in (4, 5, 6, 7))
        cmp.add("行序核对", f"H{r}", h, num(ref.cell(row=r, column=8).value))

    # ---------- 5. station source vs 参考数据 ----------
    wbs, _ = load(STATION)
    sh1 = wbs["Sheet1"]
    pairs = [(2, 2), (4, 3), (5, 4), (6, 5), (7, 6), (8, 7), (9, 8),
             (10, 9), (11, 10), (12, 11), (13, 12), (14, 13), (15, 14),
             (16, 15), (17, 16)]
    for i in range(5):
        r = 7 + i
        src = 5 + i
        for dst, scol in pairs:
            cmp.add("参考数据来源", f"{openpyxl_col(dst)}{r}",
                    sh1.cell(row=src, column=scol).value,
                    ref.cell(row=r, column=dst).value)

    # ---------- 6. v2 static values vs v1 cache (same cell map) ----------
    # (already summarised above; keep a CSV of v2 formulas lacking cache)

    path = os.path.join(AUDIT_DIR, "out")
    os.makedirs(path, exist_ok=True)
    cmp.write(os.path.join(path, "workbook_compare.csv"))
    total, bad = cmp.summary()
    print(f"[A] compared {total} cells, mismatches={len(bad)}")
    for b in bad[:25]:
        print("   DIFF", b)
    print("wrote", os.path.join(path, "workbook_compare.csv"))


def openpyxl_col(n):
    s = ""
    while n:
        n, r = divmod(n - 1, 26)
        s = chr(65 + r) + s
    return s


if __name__ == "__main__":
    main()
