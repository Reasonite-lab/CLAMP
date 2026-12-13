# -*- coding: utf-8 -*-
"""Apply the Yang-global fitted enthalpy formula
H2 = 274.72806 + 1.000483*T + 3.674194*S + 0.00348357*T*S
(T in °C, S in g/kg) to the Hainan monthly data and to the Global378 table.
"""
import os
import csv
import sys
import openpyxl
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import AUDIT_DIR, OUTDIR

GLOBAL_CANDIDATES = [
    r"C:/Users/ASUS/Documents/ChatGPT/new/repo2/Global378+Tibet15+Fossil73_更正.xlsx",
    r"C:/Users/ASUS/Desktop/Global378+Tibet15+Fossil73_更正.xlsx",
]
SITES = ["105", "106", "107", "108", "109", "104"]


def h2(T, S):
    return 274.72806 + 1.000483 * T + 3.674194 * S + 0.00348357 * T * S


def hainan():
    src = os.path.join(AUDIT_DIR, "out", "enthalpy_hainan_monthly.csv")
    rows = list(csv.DictReader(open(src, encoding="utf-8-sig")))
    out = []
    for r in rows:
        T, S = float(r["T"]), float(r["SH"])
        out.append(dict(site=r["site"], month=int(r["month"]), T=T, SH=S,
                        H1=float(r["H"]), H2=h2(T, S)))
    dst = os.path.join(AUDIT_DIR, "out", "enthalpy_h2_hainan_monthly.csv")
    with open(dst, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=["site", "month", "T", "SH", "H1", "H2"])
        w.writeheader()
        w.writerows(out)
    print("[Hainan] site  H1_monthly  H2_monthly  diff")
    for s in SITES:
        rs = [x for x in out if x["site"] == s]
        h1 = np.mean([x["H1"] for x in rs])
        h2m = np.mean([x["H2"] for x in rs])
        print(f"  {s:5s} {h1:10.2f} {h2m:11.2f} {h2m-h1:+6.2f}")
    print("  wrote", dst)


def global378():
    path = next((p for p in GLOBAL_CANDIDATES if os.path.exists(p)), None)
    if not path:
        print("[Global378] file not found, skipped")
        return
    wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
    rows = list(wb["plants"].iter_rows(values_only=True))
    hdr = rows[0]
    ci = {n: i for i, n in enumerate(hdr)}
    out = []
    for r in rows[1:]:
        if not (isinstance(r[ci["MAT"]], (int, float)) and isinstance(r[ci["SH"]], (int, float))):
            continue
        T, S, EN = float(r[ci["MAT"]]), float(r[ci["SH"]]), float(r[ci["ENTHAL"]])
        out.append(dict(region=r[ci["REGION"]], sample=r[ci["Sample"]],
                        MAT=T, SH=S, ENTHAL=EN, H2=h2(T, S), diff=EN - h2(T, S)))
    wb.close()
    d = np.array([x["diff"] for x in out])
    print(f"\n[Global378] n={len(out)}  EN-H2: mean {d.mean():+.4f}  median {np.median(d):+.4f}  "
          f"max|d| {np.abs(d).max():.3f}  n(|d|>1)={int((np.abs(d) > 1).sum())}")
    big = sorted(out, key=lambda x: -abs(x["diff"]))[:15]
    print("  outliers (|EN-H2|>1):")
    for x in big:
        if abs(x["diff"]) > 1:
            print(f"    {str(x['sample'])[:40]:40s} EN={x['ENTHAL']:8.2f} H2={x['H2']:8.2f} d={x['diff']:+8.2f}")
    for x in out:
        if str(x["sample"]).startswith("Hainan Island") and str(x["sample"]).endswith("China"):
            print(f"  {str(x['sample']):24s} EN={x['ENTHAL']:8.2f} H2={x['H2']:8.2f} d={x['diff']:+.3f}")
    dst = os.path.join(AUDIT_DIR, "out", "enthalpy_h2_global378_residuals.csv")
    with open(dst, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(out[0].keys()))
        w.writeheader()
        w.writerows(out)
    print("  wrote", dst)


if __name__ == "__main__":
    hainan()
    global378()
