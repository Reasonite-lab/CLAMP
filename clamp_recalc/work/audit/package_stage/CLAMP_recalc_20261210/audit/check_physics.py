# -*- coding: utf-8 -*-
"""B. Independent physical recomputation (numpy, separate code path) plus
documented example checks and edge cases.
"""
import os
import sys
import math
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import V1, AUDIT_DIR, SITES, load, num, monthly_inputs, agg_values

G = 9.80665
RD = 287.05
T0 = 273.15


def block(rows):
    D = np.array([num(d["alt"]) for d in rows], float)
    E = np.array([num(d["gralt"]) for d in rows], float)
    Ta = np.array([num(d["tavg"]) for d in rows], float)
    Pr = np.array([num(d["prec"]) for d in rows], float)
    Vp = np.array([num(d["vapr"]) for d in rows], float)
    Ga = np.array([num(d["gamma"]) for d in rows], float)
    Pe = np.array([num(d["pe"]) for d in rows], float)
    He = np.array([num(d["he"]) for d in rows], float)

    Tc = Ta - Ga * (D - E) / 1000.0
    es = 6.112 * np.exp(17.67 * Tc / (Tc + 243.5))
    e = np.minimum(10.0 * Vp, es)
    P = Pe * np.exp(-G * (D - He) / (RD * (Tc + T0 + Ga * (D - He) / 2000.0)))
    sh = 622.0 * e / (P - 0.378 * e)
    h0 = 1.004 * Tc + 2.501 * sh + 0.000842 * Tc * sh
    q3 = np.array([(Pr[m] + Pr[(m + 1) % 12] + Pr[(m + 2) % 12]) / 10.0 for m in range(12)])
    return dict(Tc=Tc, es=es, e=e, P=P, sh=sh, h0=h0, q3=q3, Pr=Pr, Vp=Vp,
                Ta=Ta, Pe=Pe, He=He)


def main():
    wb, _ = load(V1)
    ws = wb["逐月计算"]
    worst_all = 0.0
    print("site  MAT      WMMT     CMMT    GROW  GSP      WET      DRY      RH       SH       ENTHAL")
    for si, s in enumerate(SITES):
        rows = monthly_inputs(ws, si)
        b = block(rows)
        grow = int((b["Tc"] >= 10).sum())
        gsp = b["Pr"][b["Tc"] >= 10].sum() / 10.0
        vals = dict(
            MAT=b["Tc"].mean(), WMMT=b["Tc"].max(), CMMT=b["Tc"].min(),
            GROWSEAS=grow, GSP=gsp, MMGSP=gsp / grow if grow else "",
            WET=b["q3"].max(), DRY=b["q3"].min(),
            RH=(100.0 * b["e"] / b["es"]).mean(),
            SH=b["sh"].mean(), ENTHAL=b["h0"].mean())
        cached = agg_values(wb["试算对照"], 7 + si)
        keys = {"MAT": "mat", "WMMT": "wmmt", "CMMT": "cmmt", "GROWSEAS": "growseas",
                "GSP": "gsp", "MMGSP": "mmgsp", "WET": "wet", "DRY": "dry",
                "RH": "rh", "SH": "sh", "ENTHAL": "enthal"}
        for k, ck in keys.items():
            v, cv = vals[k], cached[ck]
            if isinstance(cv, (int, float)):
                worst_all = max(worst_all, abs(v - cv))
        print(f"{si+1}  {vals['MAT']:8.4f} {vals['WMMT']:8.4f} {vals['CMMT']:8.4f} "
              f"{vals['GROWSEAS']:4d}  {vals['GSP']:8.4f} {vals['WET']:8.4f} {vals['DRY']:8.4f} "
              f"{vals['RH']:8.4f} {vals['SH']:8.4f} {vals['ENTHAL']:8.4f}")
        # saturation-limited months
        sat = np.where(10.0 * b["Vp"] >= b["es"])[0] + 1
        if len(sat):
            print(f"   saturation-clamped months: {list(sat)}  "
                  f"max(10*Vapr-es)={np.max(10*b['Vp']-b['es']):.6f} hPa")
    print(f"\n[B] max |independent - 试算对照 cache| = {worst_all:.3e}")

    # documented example: Hainan 4 Aug (row 50)
    r = 50
    D = num(ws.cell(row=r, column=4).value); E = num(ws.cell(row=r, column=5).value)
    Ta = num(ws.cell(row=r, column=6).value); Vp = num(ws.cell(row=r, column=8).value)
    Ga = num(ws.cell(row=r, column=9).value); Pe = num(ws.cell(row=r, column=18).value)
    He = num(ws.cell(row=r, column=19).value)
    Tc = Ta - Ga * (D - E) / 1000
    es = 6.112 * math.exp(17.67 * Tc / (Tc + 243.5))
    print(f"\nHainan 4 / Aug: 10*Vapr={10*Vp:.6f} hPa, es={es:.6f} hPa, "
          f"clamped={'yes' if 10*Vp>=es else 'no'}, e={min(10*Vp,es):.6f}")
    print(f"  docx states 10*Vapr=25.641999, es=25.412062, e=25.412062")

    # documented sums for Hainan 1
    rows = monthly_inputs(ws, 0)
    b = block(rows)
    print(f"\nHainan 1 sums: sumT={b['Tc'].sum():.6f} (docx 238.135400)  "
          f"sumPrec={b['Pr'].sum():.6f} (docx 1577.22760 mm)")
    print(f"  WET window={int(np.argmax(b['q3']))+1}-{int(np.argmax(b['q3']))+3} "
          f"value={b['q3'].max()*10:.5f} mm (docx 801.46920)")
    print(f"  DRY window={int(np.argmin(b['q3']))+1}-{int(np.argmin(b['q3']))+3} "
          f"value={b['q3'].min()*10:.5f} mm (docx 78.76760)")
    print(f"  sumRH={(100*b['e']/b['es']).sum():.6f} (docx 1015.427545)  "
          f"sumSH={b['sh'].sum():.6f} (docx 170.753705)  sumH0={b['h0'].sum():.6f} (docx 669.097539)")

    # sanity: Magnus es at 20 C vs known value
    print(f"\nMagnus check: es(20C)={6.112*math.exp(17.67*20/(20+243.5)):.3f} hPa (ref ~23.37)")
    # alt formula for SH: mixing ratio -> q
    w = 622.0 * b["e"] / (b["P"] - 0.378 * b["e"])
    q = w / (1 + w / 1000.0)
    print(f"SH alt (q from w) max diff = {np.max(np.abs(q - b['sh'])):.2e} g/kg")

    # H0 bound logic for reference table
    ref = wb["参考数据"]
    print("\nH0 bounds (0C basis) vs station reference ENTHAL:")
    for i in range(5):
        rr = 7 + i
        MAT = num(ref.cell(row=rr, column=7).value); CMMT = num(ref.cell(row=rr, column=9).value)
        WMMT = num(ref.cell(row=rr, column=8).value); SH = num(ref.cell(row=rr, column=16).value)
        EN = num(ref.cell(row=rr, column=17).value)
        lo = 1.004 * MAT + 2.501 * SH + 0.000842 * CMMT * SH
        hi = 1.004 * MAT + 2.501 * SH + 0.000842 * WMMT * SH
        print(f"  row{rr}: EN={EN:.4f}  [{lo:.3f}, {hi:.3f}]  inside={lo<=EN<=hi}")


if __name__ == "__main__":
    main()
