# -*- coding: utf-8 -*-
"""Apply the user-supplied moist-enthalpy formula to both tables.

H = [1.004(1-q) + 4.19q](T + 273.15) + (2501 - 2.33T)q
T in °C, q in kg/kg (SH/1000), H in kJ/kg (K basis).

Outputs:
  work/audit/out/enthalpy_compare_global378.csv  (393 rows)
  work/audit/out/enthalpy_compare_hainan.csv    (station / HiRes / recalc)
"""
import os
import sys
import csv
import openpyxl
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import OUTDIR, AUDIT_DIR, load, num

GLOBAL_CANDIDATES = [
    r"C:/Users/ASUS/Documents/ChatGPT/new/repo2/Global378+Tibet15+Fossil73_更正.xlsx",
    r"C:/Users/ASUS/Desktop/Global378+Tibet15+Fossil73_更正.xlsx",
]


def h_img(T, SH):
    q = SH / 1000.0
    return (1.004 * (1 - q) + 4.19 * q) * (T + 273.15) + (2501 - 2.33 * T) * q


def global378():
    path = next((p for p in GLOBAL_CANDIDATES if os.path.exists(p)), None)
    if not path:
        print("[Global378] file not found, skipped")
        return
    wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
    rows = list(wb["plants"].iter_rows(values_only=True))
    hdr = rows[0]
    ci = {n: i for i, n in enumerate(hdr)}
    data = [r for r in rows[1:]
            if isinstance(r[ci["MAT"]], (int, float)) and isinstance(r[ci["SH"]], (int, float))]
    out = []
    for r in data:
        T, SH, EN = float(r[ci["MAT"]]), float(r[ci["SH"]]), float(r[ci["ENTHAL"]])
        H = h_img(T, SH)
        out.append(dict(region=r[ci["REGION"]], sample=r[ci["Sample"]],
                        lat=r[ci[" Latitude        "]] if " Latitude        " in ci else None,
                        lon=r[ci["Longitude"]], elev=r[ci["Elevation"]],
                        MAT=T, SH=SH, H=H, ENTHAL=EN, diff=EN - H, pct=100 * (EN / H - 1)))
    d = np.array([x["diff"] for x in out])
    ratio = np.array([x["ENTHAL"] / x["H"] for x in out])
    print(f"[Global378] n={len(out)}  table-H: mean {d.mean():+.2f}  median {np.median(d):+.2f}  "
          f"mean ratio {ratio.mean():.4f}  max|d| {np.abs(d).max():.1f}")
    for key in ("Munar", "Akagawa"):
        for x in out:
            if key.lower() in str(x["sample"]).lower():
                print(f"  {key:8s} MAT={x['MAT']:.3f} SH={x['SH']:.3f} H={x['H']:.2f} "
                      f"table={x['ENTHAL']:.2f} diff={x['diff']:+.2f} ({x['pct']:+.2f}%)")
                break
    wb.close()
    path_out = os.path.join(AUDIT_DIR, "out", "enthalpy_compare_global378.csv")
    os.makedirs(os.path.dirname(path_out), exist_ok=True)
    with open(path_out, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(out[0].keys()))
        w.writeheader()
        w.writerows(out)
    print("  wrote", path_out)


def hainan():
    wb, _ = load(os.path.join(OUTDIR, "海南样点_CLAMP复算.xlsx"))
    ref, cmp = wb["参考数据"], wb["试算对照"]
    rows = []
    print("\n[Hainan] station table (annual MAT/SH, ÷10 scale)")
    for i in range(5):
        T = num(ref.cell(row=7 + i, column=7).value)
        SH = num(ref.cell(row=7 + i, column=16).value)
        EN = num(ref.cell(row=7 + i, column=17).value)
        H = h_img(T, SH)
        rows.append(dict(table="station", name=ref.cell(row=7 + i, column=2).value,
                         MAT=T, SH=SH, H=H, H_scaled=H / 10.0, value=EN,
                         diff=EN - H / 10.0, pct=100 * (EN / (H / 10.0) - 1)))
        print(f"  {rows[-1]['name']:16s} T={T:7.4f} SH={SH:7.4f} H={H:7.2f} H/10={H/10:7.3f} "
              f"EN={EN:7.3f} diff={EN-H/10:+.3f}")
    print("\n[Hainan] HiRes table (annual MAT/SH, ×1 scale)")
    for i in range(6):
        T = num(ref.cell(row=17 + i, column=7).value)
        SH = num(ref.cell(row=17 + i, column=16).value)
        EN = num(ref.cell(row=17 + i, column=17).value)
        H = h_img(T, SH)
        rows.append(dict(table="HiRes", name=ref.cell(row=17 + i, column=2).value,
                         MAT=T, SH=SH, H=H, H_scaled=H, value=EN,
                         diff=EN - H, pct=100 * (EN / H - 1)))
        print(f"  {rows[-1]['name']:16s} T={T:7.3f} SH={SH:7.3f} H={H:7.2f} EN={EN:7.2f} "
              f"diff={EN-H:+.2f} ({rows[-1]['pct']:+.2f}%)")
    print("\n[Hainan] workbook H0 column (0 °C formula, monthly average)")
    ws = wb["逐月计算"]
    for i in range(6):
        T = num(cmp.cell(row=7 + i, column=8).value)
        SH = num(cmp.cell(row=7 + i, column=17).value)
        EN = num(cmp.cell(row=7 + i, column=18).value)
        Hm = sum(h_img(num(ws.cell(row=7 + 12 * i + m, column=11).value),
                       num(ws.cell(row=7 + 12 * i + m, column=15).value))
                 for m in range(12)) / 12.0
        Hann = h_img(T, SH)
        rows.append(dict(table="recalc_H0", name=cmp.cell(row=7 + i, column=2).value,
                         MAT=T, SH=SH, H=Hm, H_scaled=Hm, value=EN,
                         diff=Hm - EN, pct=100 * (Hm / EN - 1)))
        print(f"  {rows[-1]['name']:16s} T={T:7.4f} SH={SH:7.4f} "
              f"H_monthly={Hm:7.2f} H_annual={Hann:7.2f} H0={EN:7.2f} H-H0={Hm-EN:+.2f}")
    path_out = os.path.join(AUDIT_DIR, "out", "enthalpy_compare_hainan.csv")
    with open(path_out, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    print("  wrote", path_out)


if __name__ == "__main__":
    global378()
    hainan()
