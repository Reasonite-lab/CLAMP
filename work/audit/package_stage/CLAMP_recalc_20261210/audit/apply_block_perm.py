# -*- coding: utf-8 -*-
"""Apply the detected block rotations and recompute all 11 variables."""
import os
import csv
import numpy as np

import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from compare_s25_all import bilinear_grid, extract_elev

BASE = r"D:/worldclim2"
SITES = r"C:/Users/ASUS/Documents/ChatGPT/clamp/work/audit/data/s25_sites_final.csv"


def main():
    rows = list(csv.DictReader(open(SITES, encoding="utf-8-sig")))
    n = len(rows)
    perm = np.load(os.path.join(BASE, "s25_perm_block.npz"))["perm"]
    lat = np.array([float(r["lat"]) for r in rows])[perm]
    lon = np.array([float(r["lon"]) for r in rows])[perm]
    hs = np.array([float(r["elev"]) for r in rows])[perm]
    tavg = np.load(os.path.join(BASE, "wc20_tavg.npz"))["values"][perm]
    prec = np.load(os.path.join(BASE, "wc20_prec.npz"))["values"][perm]
    vapr = np.load(os.path.join(BASE, "wc20_vapr.npz"))["values"][perm]
    tavg = np.where(tavg <= -1000, np.nan, tavg)
    prec = np.where(prec <= -1000, np.nan, prec)
    vapr = np.where(vapr <= -100, np.nan, vapr)
    e = np.load(os.path.join(BASE, "era40_fields.npz"))
    g = e["gamma"]
    glat = 90.0 - 2.5 * np.arange(73)
    glon = 2.5 * np.arange(144)
    gam = np.array([bilinear_grid(g[m], glat, glon, lat, lon) for m in range(12)]).T
    hraw = extract_elev(lat, lon)
    valid = (hraw > -1000) & np.all(np.isfinite(tavg), 1) & np.all(np.isfinite(prec), 1) & np.all(np.isfinite(vapr), 1)
    hg = np.where(hraw > -1000, hraw, hs)
    Ts = tavg - gam * (hs[:, None] - hg[:, None]) / 1000.0

    def rep(lab, val):
        ref = np.array([float(r[lab]) for r in rows])
        d = val - ref
        m = valid
        dd = d[m]
        print(f"{lab:8s} bias {dd.mean():+8.3f} RMSE {np.sqrt(np.mean(dd**2)):8.3f} "
              f"<0.5 {np.mean(np.abs(dd)<0.5)*100:4.0f}%  <1 {np.mean(np.abs(dd)<1)*100:4.0f}%", flush=True)

    MAT = Ts.mean(1); WMMT = Ts.max(1); CMMT = Ts.min(1)
    grow = (Ts >= 10).sum(1)
    gsp = np.where(Ts >= 10, prec, 0).sum(1) / 10.0
    mmgsp = gsp / np.maximum(grow, 1)
    q3 = np.array([[(prec[i, m] + prec[i, (m+1) % 12] + prec[i, (m+2) % 12]) / 10.0 for m in range(12)] for i in range(n)])
    wet = q3.max(1); dry = q3.min(1)
    es = 6.112 * np.exp(17.67 * Ts / (Ts + 243.5))
    ev = np.minimum(10.0 * vapr, es)
    RH = np.nanmean(100.0 * ev / es, axis=1)
    Pstd = 1013.25 * (1 - 2.25577e-5 * hs) ** 5.25588
    sh = (622.0 * ev / (Pstd[:, None] - 0.378 * ev)).mean(1)
    q = 622.0 * ev / (Pstd[:, None] - 0.378 * ev) / 1000.0
    h1 = (1.004 * (1 - q) + 4.19 * q) * (Ts + 273.15) + (2501 - 2.33 * Ts) * q
    # 2026-12-08 定案：官方 ENTHAL = H2/10（H2 为 Yang 全局拟合式），替代旧的 h1/10
    ent = (274.72806 + 1.000483 * MAT + 3.674194 * sh + 0.00348357 * MAT * sh) / 10.0
    for lab, val in (("MAT", MAT), ("WMMT", WMMT), ("CMMT", CMMT), ("GROWSEAS", grow),
                     ("GSP", gsp), ("MMGSP", mmgsp), ("Three_WET", wet), ("Three_DRY", dry),
                     ("RH", RH), ("SH", sh), ("ENTHAL", ent)):
        rep(lab, val)

    out = r"C:/Users/ASUS/Documents/ChatGPT/clamp/work/audit/data/s25_sites_block.csv"
    with open(out, "w", newline="", encoding="utf-8-sig") as fp:
        w = csv.DictWriter(fp, fieldnames=list(rows[0].keys()))
        w.writeheader()
        for i in range(n):
            r = dict(rows[i])
            r["plants_name"] = rows[perm[i]]["plants_name"]
            r["lat"] = rows[perm[i]]["lat"]; r["lon"] = rows[perm[i]]["lon"]; r["elev"] = rows[perm[i]]["elev"]
            w.writerow(r)
    print("saved", out, flush=True)


if __name__ == "__main__":
    main()
