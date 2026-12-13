# -*- coding: utf-8 -*-
"""Apply the fitted S25 temperature strategy to the full 11-variable chain."""
import csv
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from compare_s25_all import bilinear_grid, extract_elev


BASE = r"D:/worldclim2"
SITES = r"C:/Users/ASUS/Documents/ChatGPT/clamp/work/audit/data/s25_sites_final.csv"
OUT = r"C:/Users/ASUS/Documents/ChatGPT/clamp/work/audit/out/s25_temperature_strategy_metrics.csv"


def main():
    rows = list(csv.DictReader(open(SITES, encoding="utf-8-sig")))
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
    era = np.load(os.path.join(BASE, "era40_fields.npz"))
    glat = 90.0 - 2.5 * np.arange(73)
    glon = 2.5 * np.arange(144)
    gam = np.array([bilinear_grid(era["gamma"][m], glat, glon, lat, lon)
                    for m in range(12)]).T
    hgrid_raw = extract_elev(lat, lon)
    hgrid = np.where(hgrid_raw > -1000, hgrid_raw, hs)
    valid = ((hgrid_raw > -1000) & np.all(np.isfinite(tavg), axis=1)
             & np.all(np.isfinite(prec), axis=1)
             & np.all(np.isfinite(vapr), axis=1))

    dh = (hs - hgrid) / 1000.0
    temp = tavg + 0.07709488 - (0.03535485 * gam + 1.41001133) * dh[:, None]
    grow = (temp >= 10).sum(axis=1)
    gsp = np.where(temp >= 10, prec, 0).sum(axis=1) / 10.0
    mmgsp = gsp / np.maximum(grow, 1)
    q3 = np.array([[(prec[i, m] + prec[i, (m + 1) % 12] + prec[i, (m + 2) % 12]) / 10.0
                    for m in range(12)] for i in range(len(rows))])
    wet = q3.max(axis=1)
    dry = q3.min(axis=1)
    es = 6.112 * np.exp(17.67 * temp / (temp + 243.5))
    ev = np.minimum(10.0 * vapr, es)
    rh = np.nanmean(100.0 * ev / np.maximum(es, 1e-6), axis=1)
    pstd = 1013.25 * (1 - 2.25577e-5 * hs) ** 5.25588
    sh = (622.0 * ev / (pstd[:, None] - 0.378 * ev)).mean(axis=1)
    q = 622.0 * ev / (pstd[:, None] - 0.378 * ev) / 1000.0
    # 2026-12-08 定案：官方 ENTHAL = H2/10（Yang 全局拟合式），替代旧的 h1/10
    MAT = temp.mean(axis=1)
    enthal = (274.72806 + 1.000483 * MAT + 3.674194 * sh + 0.00348357 * MAT * sh) / 10.0
    values = {
        "MAT": MAT,
        "WMMT": temp.max(axis=1),
        "CMMT": temp.min(axis=1),
        "GROWSEAS": grow,
        "GSP": gsp,
        "MMGSP": mmgsp,
        "Three_WET": wet,
        "Three_DRY": dry,
        "RH": rh,
        "SH": sh,
        "ENTHAL": enthal,
    }
    print("valid", int(valid.sum()), "of", len(rows))
    metrics = []
    for name, value in values.items():
        ref = np.array([float(r[name]) for r in rows])
        d = value[valid] - ref[valid]
        metrics.append((name, float(d.mean()), float(np.sqrt(np.mean(d * d))), int(d.size)))
        print(f"{name:8s} bias {d.mean():+8.3f} RMSE {np.sqrt(np.mean(d * d)):8.3f} n={d.size}")
    with open(OUT, "w", newline="", encoding="utf-8-sig") as fp:
        writer = csv.writer(fp)
        writer.writerow(["variable", "bias", "rmse", "n"])
        writer.writerows(metrics)
    print("saved", OUT)


if __name__ == "__main__":
    main()
