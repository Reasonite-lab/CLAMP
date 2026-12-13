# -*- coding: utf-8 -*-
"""D3. What convention does CLAMP actually use for ENTHAL?

Downloads (and caches) the official CLAMP 11-variable calibration climate
files, then compares three things against the workbook's H0 formula:
  * the 144 official calibration sites,
  * the 5 station-table ENTHAL values,
  * the 6 HiResGRIDMet values.
"""
import os
import io
import csv
import sys
import urllib.request
import zipfile
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import AUDIT_DIR, DATA_DIR, OUTDIR, load, num

URLS = [
    ("WorldClim2", "https://www.plantplus.cn/clamp/AZfiles/brcAZfiles/brc_zipped/WorldClim2_GRIDMet_3brAZ_11var.csv.zip",
     "WorldClim2_GRIDMet_3brAZ_11var.csv"),
    ("CRU2160", "https://www.plantplus.cn/clamp/AZfiles/brcAZfiles/brc_zipped/CRU2160_GRIDMet_3brAZ_11var.csv.zip",
     "CRU2160_GRIDMet_3brAZ_11var.csv"),
]

CPD, CW, CPV, L0 = 1.005, 4.19, 1.86, 2501.0
T0 = 273.15


def fetch(url, inner):
    os.makedirs(DATA_DIR, exist_ok=True)
    cache = os.path.join(DATA_DIR, inner)
    if os.path.exists(cache):
        text = open(cache, encoding="utf-8-sig").read()
    else:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        raw = urllib.request.urlopen(req, timeout=40).read()
        z = zipfile.ZipFile(io.BytesIO(raw))
        text = z.read(inner).decode("utf-8-sig")
        open(cache, "w", encoding="utf-8-sig", newline="").write(text)
    return list(csv.DictReader(io.StringIO(text)))


def h0(T, q):
    """workbook formula: 0 °C reference, T in °C, q in g/kg"""
    return 1.004 * T + 2.501 * q + 0.000842 * T * q


def hk(T, q):
    """same formula but with T in K (absolute baseline)"""
    return 1.004 * (T + T0) + 2.501 * q + 0.000842 * (T + T0) * q


def forest(T, q):
    """Forest et al. (1999) moist enthalpy, T in °C, q in g/kg"""
    tk = T + T0
    qq = q / 1000.0
    cp = CPD * (1 - qq) + CW * qq
    lv = L0 + (tk - T0) * (CPV - CW)
    return cp * tk + lv * qq


def fit_empirical(rows):
    """OLS fit of EN = a + b*MAT + c*SH + d*MAT*SH.

    This is a numerical description of the values in the official CLAMP
    calibration files, NOT an official formula.  Returns
    (coef, max_abs_residual, MAT, SH, EN).
    """
    MAT = np.array([float(r["MAT"]) for r in rows])
    SH = np.array([float(r["SH"]) for r in rows])
    EN = np.array([float(r["ENTHAL"]) for r in rows])
    X = np.column_stack([np.ones_like(MAT), MAT, SH, MAT * SH])
    coef, *_ = np.linalg.lstsq(X, EN, rcond=None)
    pred = X @ coef
    return coef, float(np.abs(EN - pred).max()), MAT, SH, EN


def main():
    wb, _ = load(os.path.join(OUTDIR, "海南样点_CLAMP复算.xlsx"))
    ref = wb["参考数据"]
    station = []
    for i in range(5):
        r = 7 + i
        station.append(dict(
            name=ref.cell(row=r, column=2).value,
            MAT=num(ref.cell(row=r, column=7).value),
            WMMT=num(ref.cell(row=r, column=8).value),
            CMMT=num(ref.cell(row=r, column=9).value),
            SH=num(ref.cell(row=r, column=16).value),
            EN=num(ref.cell(row=r, column=17).value)))
    hires = []
    for i in range(6):
        r = 17 + i
        hires.append(dict(
            name=ref.cell(row=r, column=2).value,
            MAT=num(ref.cell(row=r, column=7).value),
            WMMT=num(ref.cell(row=r, column=8).value),
            SH=num(ref.cell(row=r, column=16).value),
            EN=num(ref.cell(row=r, column=17).value)))

    coefs = {}
    fits = {}
    for label, url, inner in URLS:
        rows = fetch(url, inner)
        coef, resid, MAT, SH, EN = fit_empirical(rows)
        coefs[label] = coef
        fits[label] = (coef, resid)
        print(f"\n=== official CLAMP calibration: {label} (n={len(rows)}) ===")
        print(f"  ENTHAL range: {EN.min():.3f} .. {EN.max():.3f} kJ/kg")
        print(f"  fit EN = a + b*MAT + c*SH + d*MAT*SH")
        print(f"    a={coef[0]:.6f} b={coef[1]:.6f} c={coef[2]:.6f} d={coef[3]:.8f}  max resid={resid:.5f}")
        for lab, f in (("0C formula", h0(MAT, SH)),
                       ("K  formula", hk(MAT, SH)),
                       ("K/10", hk(MAT, SH) / 10.0),
                       ("Forest", forest(MAT, SH))):
            d = EN - f
            print(f"    vs {lab:11s}: mean diff={d.mean():+9.3f}  max|diff|={np.abs(d).max():9.3f}")

    # persist the empirical fit (coefficients + residual) for reproducibility
    outdir = os.path.join(AUDIT_DIR, "out")
    os.makedirs(outdir, exist_ok=True)
    with open(os.path.join(outdir, "enthalpy_fit.csv"), "w", newline="", encoding="utf-8-sig") as f:
        import csv as _csv
        w = _csv.writer(f)
        w.writerow(["source", "a", "b_MAT", "c_SH", "d_MATxSH", "max_abs_residual"])
        for lab, (c, r) in fits.items():
            w.writerow([lab, f"{c[0]:.6f}", f"{c[1]:.6f}", f"{c[2]:.6f}", f"{c[3]:.8f}", f"{r:.5f}"])

    coef = coefs["WorldClim2"]
    print("\n--- station table vs official calibration relation ---")
    for s in station:
        pred = coef[0] + coef[1] * s["MAT"] + coef[2] * s["SH"] + coef[3] * s["MAT"] * s["SH"]
        print(f"  {s['name']:16s} MAT={s['MAT']:7.4f} SH={s['SH']:7.4f} EN={s['EN']:8.4f} "
              f"pred={pred:8.4f} diff={s['EN']-pred:+.4f} | 0C={h0(s['MAT'], s['SH']):7.2f} "
              f"K={hk(s['MAT'], s['SH']):7.2f} K/10={hk(s['MAT'], s['SH'])/10:6.2f} "
              f"Forest={forest(s['MAT'], s['SH']):7.2f}")

    print("\n--- HiResGRIDMet table vs same relation (published scale) ---")
    for s in hires:
        pred = coef[0] + coef[1] * s["MAT"] + coef[2] * s["SH"] + coef[3] * s["MAT"] * s["SH"]
        print(f"  {s['name']:16s} MAT={s['MAT']:7.3f} SH={s['SH']:7.3f} EN={s['EN']:8.3f} "
              f"pred={pred:8.3f} EN/pred={s['EN']/pred:6.2f} Forest={forest(s['MAT'], s['SH']):8.2f} "
              f"EN-Forest={s['EN']-forest(s['MAT'], s['SH']):+6.2f}")

    print("\n--- docx §7.1 cited example: MAT=15.1, SH=8.5, ENTHAL=32.1 ---")
    T, q = 15.1, 8.5
    print(f"  0C formula = {h0(T, q):.2f}   K formula = {hk(T, q):.2f}   K/10 = {hk(T, q)/10:.2f}")
    pred = coef[0] + coef[1] * T + coef[2] * q + coef[3] * T * q
    print(f"  official calibration relation = {pred:.2f}   cited value = 32.1")
    print("\n  => the cited 32.1 matches the calibration scale (K/10), NOT the 0 °C formula.")

    # 10x relation
    print("\n--- scale relation station vs HiRes ---")
    ratios = []
    for st, hi in zip(station, hires[:5]):
        ratios.append(hi["EN"] / st["EN"])
        print(f"  {st['name']:16s} station={st['EN']:8.4f} HiRes={hi['EN']:8.3f} ratio={hi['EN']/st['EN']:6.2f}")
    print(f"  mean ratio = {np.mean(ratios):.2f}")


if __name__ == "__main__":
    main()
