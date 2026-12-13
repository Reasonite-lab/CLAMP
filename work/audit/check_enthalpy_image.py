# -*- coding: utf-8 -*-
"""Check the moist-enthalpy formula supplied by the user:

    H = [1.004(1-q) + 4.19q](T + 273.15) + (2501 - 2.33T) q

with T in °C and q in kg/kg (i.e. the Forest et al. 1999 definition with
cpd = 1.004).  Compare it with the official CLAMP calibration files and with
the recalculation's monthly T/SH.
"""
import os
import csv
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import OUTDIR, DATA_DIR, load, num, SITES, monthly_inputs

CPD, CW, L0, DLV = 1.004, 4.19, 2501.0, 2.33


def h_img(T, q_gkg):
    q = q_gkg / 1000.0
    return (CPD * (1 - q) + CW * q) * (T + 273.15) + (L0 - DLV * T) * q


def h0(T, q):
    return 1.004 * T + 2.501 * q + 0.000842 * T * q


def main():
    print("=== official CLAMP calibration files: ENTHAL vs H_img/10 ===")
    for f in ("WorldClim2_GRIDMet_3brAZ_11var.csv", "CRU2160_GRIDMet_3brAZ_11var.csv"):
        rows = list(csv.DictReader(open(os.path.join(DATA_DIR, f), encoding="utf-8-sig")))
        MAT = [float(r["MAT"]) for r in rows]
        SH = [float(r["SH"]) for r in rows]
        EN = [float(r["ENTHAL"]) for r in rows]
        d = [e - h_img(t, q) / 10.0 for t, q, e in zip(MAT, SH, EN)]
        print(f"  {f}: mean(EN-H/10)={sum(d)/len(d):+.4f}  max|d|={max(abs(x) for x in d):.4f}")

    wb, _ = load(os.path.join(OUTDIR, "海南样点_CLAMP复算.xlsx"))
    ref, cmp = wb["参考数据"], wb["试算对照"]

    print("\n=== station table (annual MAT/SH): H_img/10 vs EN ===")
    for i in range(5):
        MAT = num(ref.cell(row=7 + i, column=7).value)
        SH = num(ref.cell(row=7 + i, column=16).value)
        EN = num(ref.cell(row=7 + i, column=17).value)
        print(f"  MAT={MAT:7.4f} SH={SH:7.4f} EN={EN:8.4f} H_img/10={h_img(MAT, SH)/10:8.4f} "
              f"diff={EN-h_img(MAT, SH)/10:+.4f}")

    print("\n=== HiRes table (annual MAT/SH): H_img vs EN ===")
    for i in range(6):
        MAT = num(ref.cell(row=17 + i, column=7).value)
        SH = num(ref.cell(row=17 + i, column=16).value)
        EN = num(ref.cell(row=17 + i, column=17).value)
        print(f"  MAT={MAT:7.3f} SH={SH:7.3f} EN={EN:8.3f} H_img={h_img(MAT, SH):8.3f} "
              f"diff={EN-h_img(MAT, SH):+.3f}")

    print("\n=== recalculation sites: monthly H_img average ===")
    ws = wb["逐月计算"]
    for s in range(6):
        rows = monthly_inputs(ws, s)
        H = []
        for d in rows:
            T = num(ws.cell(row=d["row"], column=11).value)   # corrected monthly T
            SH = num(ws.cell(row=d["row"], column=15).value)  # monthly SH
            H.append(h_img(T, SH))
        EN = sum(H) / 12.0
        H0 = num(cmp.cell(row=7 + s, column=18).value)
        print(f"  {SITES[s]:16s} H_img={EN:8.3f}  H_img/10={EN/10:7.3f}  workbook H0={H0:7.3f}  "
              f"diff={EN-H0:+7.3f}")

    print(f"\nDemers example MAT=15.1 SH=8.5: H_img={h_img(15.1, 8.5):.3f}  "
          f"H_img/10={h_img(15.1, 8.5)/10:.3f}  (reported 32.1)")


if __name__ == "__main__":
    main()
