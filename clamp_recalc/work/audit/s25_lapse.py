# -*- coding: utf-8 -*-
"""S25 (Spicer et al. 2021, mmc25) vs the Hainan recalculation.

Goals:
  1. Pair the recalculation rows with the S25 sites via the precipitation
     fingerprint (S25 = WorldClim2_GRIDMet, ENTHAL on the /10 scale).
  2. Back out the effective temperature lapse rate Gamma_eff implied by
     S25's MAT and the recalculation's WorldClim2 grid temperature.
  3. Compare candidate lapse strategies.
"""
import os
import csv
import sys
import openpyxl
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import OUTDIR, AUDIT_DIR

S25 = r"C:/Users/ASUS/Downloads/1-s2.0-S0031018220305861-mmc25.csv"


def load_s25():
    rows = list(csv.DictReader(open(S25, encoding="utf-8-sig")))
    return {r["Sample"]: r for r in rows}


def main():
    s25 = load_s25()
    s25h = {k: v for k, v in s25.items() if "hainan" in k.lower()}

    wb = openpyxl.load_workbook(os.path.join(OUTDIR, "海南样点_CLAMP复算.xlsx"), data_only=True)
    ws = wb["逐月计算"]

    rows = []
    for i in range(6):
        r0 = 7 + 12 * i
        F = [ws.cell(row=r0 + m, column=6).value for m in range(12)]       # WorldClim2 Tavg
        G = [ws.cell(row=r0 + m, column=7).value for m in range(12)]       # Prec
        K = [ws.cell(row=r0 + m, column=11).value for m in range(12)]      # corrected T
        I = [ws.cell(row=r0 + m, column=9).value for m in range(12)]       # ERA-40 Gamma
        D = ws.cell(row=r0, column=4).value                                # site elev
        E = ws.cell(row=r0, column=5).value                                # grid elev
        gsp = sum(G) / 10.0
        # precip fingerprint: nearest S25 Hainan site
        near = sorted((abs(gsp - float(v["GSP"])), k) for k, v in s25h.items())
        fp_site = near[0][1]
        fp_mat = float(s25h[fp_site]["MAT"])
        gamma_fp = ((float(np.mean(F)) - fp_mat) / ((D - E) / 1000.0)
                    if abs(D - E) > 1e-9 else None)
        rows.append(dict(idx=i + 1, name=ws.cell(row=r0, column=2).value,
                         D=D, E=E, dh=D - E, meanF=float(np.mean(F)),
                         MAT=float(np.mean(K)), gsp=gsp,
                         gamma_era=float(np.mean(I)),
                         fp_site=fp_site, fp_diff=near[0][0], fp_MAT=fp_mat,
                         gamma_eff_fp=gamma_fp,
                         s25_site_label=None, s25_MAT=None, gamma_eff=None,
                         pred_era=None, pred_65=None, pred_60=None, pred_50=None,
                         pred_annual=None))
    # rotation pairing: S25 label k carries the climate of recalculation site k+1
    # (S25 "Mangrove" -> recalc 1, S25 "Hainan Island 1" -> recalc 2, ...)
    rotation = ["Hainan Island - Mangrove", "Hainan Island 1", "Hainan Island 2",
                "Hainan Island 3", "Hainan Island 4", "Hainan Island 5"]
    for r in rows:
        pair = rotation[r["idx"] - 1]
        s = s25.get(pair)
        if s:
            r["s25_site_label"] = pair
            r["s25_MAT"] = float(s["MAT"])
            if abs(r["dh"]) > 1e-9:
                r["gamma_eff"] = (r["meanF"] - r["s25_MAT"]) / (r["dh"] / 1000.0)
            for key, g in (("pred_era", r["gamma_era"]), ("pred_65", 6.5),
                           ("pred_60", 6.0), ("pred_50", 5.0)):
                r[key] = r["meanF"] - g * r["dh"] / 1000.0
            r["pred_annual"] = r["meanF"] - r["gamma_era"] * r["dh"] / 1000.0

    print(f"{'row':3} {'name':26} {'dh':>8} {'meanF':>8} {'MAT':>8} {'S25MAT':>8} "
          f"{'Gamma_eff':>10} {'G_era':>7} {'fp_site':28} {'fp_diff':>7}")
    for r in rows:
        ge = "" if r["gamma_eff"] is None else f"{r['gamma_eff']:10.2f}"
        print(f"{r['idx']:3d} {str(r['name']):26} {r['dh']:+8.2f} {r['meanF']:8.3f} "
              f"{r['MAT']:8.3f} {r['s25_MAT']:8.3f} {ge} {r['gamma_era']:7.2f} "
              f"{r['fp_site']:28} {r['fp_diff']:7.4f}")

    out = os.path.join(AUDIT_DIR, "out")
    os.makedirs(out, exist_ok=True)
    dst = os.path.join(out, "s25_lapse_compare.csv")
    with open(dst, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    print("\nwrote", dst)

    # strategy residuals (label pairing)
    print("\nStrategy residuals vs S25 MAT (rotation pairing, °C):")
    for key, lab in (("pred_era", "ERA-40 monthly mean Gamma"), ("pred_65", "fixed 6.5 K/km"),
                     ("pred_60", "fixed 6.0"), ("pred_50", "fixed 5.0")):
        d = [r[key] - r["s25_MAT"] for r in rows if r["s25_MAT"] is not None and r[key] is not None]
        if d:
            print(f"  {lab:28s} mean {np.mean(d):+7.2f}  RMSE {np.sqrt(np.mean(np.square(d))):6.2f}  "
                  f"per-site {[round(x,2) for x in d]}")


if __name__ == "__main__":
    main()
