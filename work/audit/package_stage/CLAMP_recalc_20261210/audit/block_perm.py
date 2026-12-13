# -*- coding: utf-8 -*-
"""Detect contiguous block rotations in the S25 table (label shift within a block),
apply them greedily, and report the remaining residuals."""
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
    lat = np.array([float(r["lat"]) for r in rows])
    lon = np.array([float(r["lon"]) for r in rows])
    hs = np.array([float(r["elev"]) for r in rows])
    tavg = np.load(os.path.join(BASE, "wc20_tavg.npz"))["values"]
    tavg = np.where(tavg <= -1000, np.nan, tavg)
    e = np.load(os.path.join(BASE, "era40_fields.npz"))
    g = e["gamma"]
    glat = 90.0 - 2.5 * np.arange(73)
    glon = 2.5 * np.arange(144)
    gam = np.array([bilinear_grid(g[m], glat, glon, lat, lon) for m in range(12)]).T
    hraw = extract_elev(lat, lon)
    valid = (hraw > -1000) & np.all(np.isfinite(tavg), 1)
    hg = np.where(hraw > -1000, hraw, hs)
    Ts = tavg - gam * (hs[:, None] - hg[:, None]) / 1000.0
    MATp = Ts.mean(1); WMMTp = Ts.max(1); CMMTp = Ts.min(1)
    MAT = np.array([float(r["MAT"]) for r in rows])
    WMMT = np.array([float(r["WMMT"]) for r in rows])
    CMMT = np.array([float(r["CMMT"]) for r in rows])

    c = np.abs(MATp[None, :] - MAT[:, None]) + 0.5 * np.abs(WMMTp[None, :] - WMMT[:, None]) \
        + 0.5 * np.abs(CMMTp[None, :] - CMMT[:, None])   # c[i, j]
    c[:, ~valid] = 1e6
    perm = np.arange(n)

    placed = np.zeros(n, bool)
    for _ in range(20):
        best = None
        for w in range(2, 13):
            for s in range(0, n - w + 1):
                if placed[s:s + w].any():
                    continue
                idx = np.arange(s, s + w)
                base = c[idx, idx].sum()
                if base < 1.5:
                    continue
                for k in range(1, w):
                    jdx = s + (np.arange(w) + k) % w
                    cost = c[idx, jdx].sum()
                    if cost < 0.25 * base and (best is None or cost < best[0]):
                        best = (cost, s, w, k, base)
        if best is None:
            break
        cost, s, w, k, base = best
        perm[s:s + w] = s + (np.arange(w) + k) % w
        placed[s:s + w] = True
        names = [rows[i]["s25_name"] for i in range(s, s + w)]
        print(f"block {s}-{s+w-1} shift {k}: base {base:.1f} -> {cost:.1f}  {names}", flush=True)

    changed = np.where(perm != np.arange(n))[0]
    print("changed", len(changed), flush=True)
    np.savez(os.path.join(BASE, "s25_perm_block.npz"), perm=perm)
    print("saved D:/worldclim2/s25_perm_block.npz", flush=True)


if __name__ == "__main__":
    main()
