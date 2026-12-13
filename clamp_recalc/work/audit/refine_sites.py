# -*- coding: utf-8 -*-
"""Refine the S25 site mapping with a climate-based assignment.

Detects rows where the published S25 values do not sit on the expected
coordinates (label/order shifts) and reassigns them to the best-matching
candidate site, then recomputes the 11 variables.
"""
import os
import csv
import re
import difflib
import numpy as np
from scipy.optimize import linear_sum_assignment

import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from compare_s25_all import bilinear_grid, gaussian_lats, extract_elev

BASE = r"D:/worldclim2"
SITES = r"C:/Users/ASUS/Documents/ChatGPT/clamp/work/audit/data/s25_sites_final.csv"
COLS = ["MAT", "WMMT", "CMMT", "GROWSEAS", "GSP", "MMGSP", "Three_WET", "Three_DRY", "RH", "SH", "ENTHAL"]


def n(s):
    return re.sub(r"[^a-z0-9]", "", str(s).lower())


def main():
    rows = list(csv.DictReader(open(SITES, encoding="utf-8-sig")))
    n_site = len(rows)
    lat = np.array([float(r["lat"]) for r in rows])
    lon = np.array([float(r["lon"]) for r in rows])
    hs = np.array([float(r["elev"]) for r in rows])
    names = [r["s25_name"] for r in rows]

    tavg = np.load(os.path.join(BASE, "wc20_tavg.npz"))["values"]
    prec = np.load(os.path.join(BASE, "wc20_prec.npz"))["values"]
    vapr = np.load(os.path.join(BASE, "wc20_vapr.npz"))["values"]
    tavg = np.where(tavg <= -1000, np.nan, tavg)
    prec = np.where(prec <= -1000, np.nan, prec)
    vapr = np.where(vapr <= -100, np.nan, vapr)

    e = np.load(os.path.join(BASE, "era40_fields.npz"))
    gamma_f = e["gamma"]; P_f = e["P"]; H_f = e["H"]
    glat = 90.0 - 2.5 * np.arange(73)
    glon = 2.5 * np.arange(144)
    hlat = gaussian_lats(128)
    hlon = np.linspace(0, 360 - 360 / 256, 256)

    hraw = extract_elev(lat, lon)
    hgrid = np.where(hraw > -1000, hraw, hs)
    valid = (hraw > -1000) & np.all(np.isfinite(tavg), 1) & np.all(np.isfinite(prec), 1) & np.all(np.isfinite(vapr), 1)

    gam = np.array([bilinear_grid(gamma_f[m], glat, glon, lat, lon) for m in range(12)]).T
    Ts = tavg - gam * (hs[:, None] - hgrid[:, None]) / 1000.0
    MATp = Ts.mean(1); WMMTp = Ts.max(1); CMMTp = Ts.min(1)

    target = {c: np.array([float(r[c]) for r in rows]) for c in ("MAT", "WMMT", "CMMT")}

    sim = np.zeros((n_site, n_site))
    for i in range(n_site):
        for j in range(n_site):
            if j >= i:
                r = difflib.SequenceMatcher(None, n(names[i]), n(names[j])).ratio()
                sim[i, j] = sim[j, i] = r
    cost = np.zeros((n_site, n_site))
    for i in range(n_site):
        cl = np.abs(MATp - target["MAT"][i]) + 0.5 * np.abs(WMMTp - target["WMMT"][i]) \
             + 0.5 * np.abs(CMMTp - target["CMMT"][i])
        cost[i] = cl + 8.0 * (1 - sim[i])
    # forbid assignments to invalid candidates or from invalid targets
    cost[:, ~valid] = 1e9
    cost[~valid, :] = 1e9
    for i in np.where(~valid)[0]:
        cost[i, i] = 0.0
    # require reasonable name agreement unless it is the identity
    for i in range(n_site):
        for j in range(n_site):
            if j != i and sim[i, j] < 0.45:
                cost[i, j] = 1e9

    ri, ci = linear_sum_assignment(cost)
    perm = np.zeros(n_site, dtype=int)
    perm[ri] = ci
    changed = np.where(perm != np.arange(n_site))[0]
    print("changed", len(changed), flush=True)
    for i in changed:
        j = perm[i]
        print(f"  {i:3d} {names[i][:26]:26s} -> {j:3d} {names[j][:26]:26s} "
              f"dMAT {MATp[j]-target['MAT'][i]:+6.2f}", flush=True)

    np.savez(os.path.join(BASE, "s25_perm.npz"), perm=perm, names=np.array(names))
    print("saved perm", flush=True)

    # ---- apply permutation and recompute all 11 variables ----
    lat2 = lat[perm]; lon2 = lon[perm]; hs2 = hs[perm]
    tavg2 = tavg[perm]; prec2 = prec[perm]; vapr2 = vapr[perm]
    hraw2 = extract_elev(lat2, lon2)
    hgrid2 = np.where(hraw2 > -1000, hraw2, hs2)
    valid2 = (hraw2 > -1000) & np.all(np.isfinite(tavg2), 1) & np.all(np.isfinite(prec2), 1) & np.all(np.isfinite(vapr2), 1)
    gam2 = np.array([bilinear_grid(gamma_f[m], glat, glon, lat2, lon2) for m in range(12)]).T
    Ts2 = tavg2 - gam2 * (hs2[:, None] - hgrid2[:, None]) / 1000.0

    def rep(lab, val):
        ref = np.array([float(r[lab]) for r in rows])
        d = val - ref
        m = valid2
        dd = d[m]
        print(f"{lab:8s} bias {dd.mean():+8.3f} RMSE {np.sqrt(np.mean(dd**2)):8.3f} "
              f"<0.5 {np.mean(np.abs(dd)<0.5)*100:4.0f}%  <1 {np.mean(np.abs(dd)<1)*100:4.0f}%", flush=True)

    MAT = Ts2.mean(1); WMMT = Ts2.max(1); CMMT = Ts2.min(1)
    grow = (Ts2 >= 10).sum(1)
    gsp = np.where(Ts2 >= 10, prec2, 0).sum(1) / 10.0
    mmgsp = gsp / np.maximum(grow, 1)
    q3 = np.array([[(prec2[i, m] + prec2[i, (m+1) % 12] + prec2[i, (m+2) % 12]) / 10.0 for m in range(12)] for i in range(n_site)])
    wet = q3.max(1); dry = q3.min(1)
    es = 6.112 * np.exp(17.67 * Ts2 / (Ts2 + 243.5))
    ev = np.minimum(10.0 * vapr2, es)
    RH = np.nanmean(100.0 * ev / es, axis=1)
    Pstd = 1013.25 * (1 - 2.25577e-5 * hs2) ** 5.25588
    sh = (622.0 * ev / (Pstd[:, None] - 0.378 * ev)).mean(1)
    q = 622.0 * ev / (Pstd[:, None] - 0.378 * ev) / 1000.0
    h1 = (1.004 * (1 - q) + 4.19 * q) * (Ts2 + 273.15) + (2501 - 2.33 * Ts2) * q
    ent = h1.mean(1) / 10.0
    for lab, val in (("MAT", MAT), ("WMMT", WMMT), ("CMMT", CMMT), ("GROWSEAS", grow),
                     ("GSP", gsp), ("MMGSP", mmgsp), ("Three_WET", wet), ("Three_DRY", dry),
                     ("RH", RH), ("SH", sh), ("ENTHAL", ent)):
        rep(lab, val)
    # save refined table
    out = r"C:/Users/ASUS/Documents/ChatGPT/clamp/work/audit/data/s25_sites_refined.csv"
    with open(out, "w", newline="", encoding="utf-8-sig") as fp:
        w = csv.DictWriter(fp, fieldnames=list(rows[0].keys()))
        w.writeheader()
        for i in range(n_site):
            r = dict(rows[i])
            r["plants_name"] = rows[perm[i]]["plants_name"]
            r["lat"] = rows[perm[i]]["lat"]; r["lon"] = rows[perm[i]]["lon"]; r["elev"] = rows[perm[i]]["elev"]
            w.writerow(r)
    print("saved", out, flush=True)


if __name__ == "__main__":
    main()
