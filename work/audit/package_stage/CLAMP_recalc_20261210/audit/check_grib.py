# -*- coding: utf-8 -*-
"""C. Re-derive the ERA-40 inputs (lapse rate, model-level pressure/elevation)
from the two GRIB files and compare with the workbook input columns.
"""
import os
import sys
import csv
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import OUTDIR, AUDIT_DIR, SITES, load, num
import grib1

TZ = os.path.join(OUTDIR, "ERA40_1970-2000_T_Z_925-850-700hPa.grib")
LN = os.path.join(OUTDIR, "ERA40_1970-2000_LNSP_ZS.grib")
G = 9.80665
LEVELS = (925, 850, 700)

# site coordinates (from 参考数据)
SITE_LAT = [18.742, 18.737, 18.723, 18.717, 18.711, 20.002]
SITE_LON = [108.838, 108.868, 108.838, 108.872, 108.788, 110.538]


def bilinear(grid, arr, lat, lon):
    lats = np.asarray(grid.lats, float)
    lons = np.asarray(grid.lons, float)
    order = np.argsort(lats)
    lats = lats[order]
    j0 = max(0, min(int(np.searchsorted(lats, lat) - 1), len(lats) - 2))
    i0 = max(0, min(int(np.searchsorted(lons, lon) - 1), len(lons) - 2))
    v = (lat - lats[j0]) / (lats[j0 + 1] - lats[j0])
    u = (lon - lons[i0]) / (lons[i0 + 1] - lons[i0])
    a = arr[order]
    return ((1 - u) * (1 - v) * a[j0, i0] + u * (1 - v) * a[j0, i0 + 1]
            + (1 - u) * v * a[j0 + 1, i0] + u * v * a[j0 + 1, i0 + 1])


def gamma_of(t, z):
    z = np.asarray(z) / G
    t = np.asarray(t)
    zb, tb = z.mean(), t.mean()
    b = np.sum((z - zb) * (t - tb)) / np.sum((z - zb) ** 2)
    return -b * 1000.0


def corners_2p5(lat, lon):
    step = 2.5
    latS = np.floor(lat / step) * step
    latN = latS + step
    lonW = np.floor(lon / step) * step
    lonE = lonW + step
    u = (lon - lonW) / step
    v = (latN - lat) / step
    w = [(1 - u) * (1 - v), u * (1 - v), (1 - u) * v, u * v]
    pts = [(latN, lonW), (latN, lonE), (latS, lonW), (latS, lonE)]
    return pts, w


def main():
    ws = load(os.path.join(OUTDIR, "海南样点_CLAMP复算.xlsx"))[0]["逐月计算"]

    # ---------- lapse rate (interpolate Γ, per the documented method) ----------
    first = next(grib1.iter_messages(TZ))
    grid = first.grid
    site_corners = [corners_2p5(SITE_LAT[s], SITE_LON[s]) for s in range(6)]
    all_pts = sorted({p for pts, _ in site_corners for p in pts})
    idx = {p: grib1.index_of(grid, p[0], p[1]) for p in all_pts}

    T = {p: {m: {lev: [] for lev in LEVELS} for m in range(1, 13)} for p in all_pts}
    Z = {p: {m: {lev: [] for lev in LEVELS} for m in range(1, 13)} for p in all_pts}
    for msg in grib1.iter_messages(TZ):
        if msg.level not in LEVELS or msg.param not in (129, 130):
            continue
        a = msg.values.reshape(msg.grid.nj, msg.grid.ni)
        for p in all_pts:
            i, j = idx[p]
            (T if msg.param == 130 else Z)[p][msg.month][msg.level].append(a[i, j])

    # Table 3: January corner Γ around Hainan 1
    pts1, _ = corners_2p5(SITE_LAT[0], SITE_LON[0])
    jan_g = [gamma_of([np.mean(T[p][1][lev]) for lev in LEVELS],
                      [np.mean(Z[p][1][lev]) for lev in LEVELS]) for p in pts1]
    print("Table 3 check (Jan corner Γ):", [round(float(g), 8) for g in jan_g])
    print("  docx: 2.96662034 3.16644894 3.27945652 3.15508634")
    print("Table 2 check (NW corner, Jan):")
    for lev in LEVELS:
        print(f"  {lev}: z={np.mean(Z[pts1[0]][1][lev])/G:.6f} "
              f"T={np.mean(T[pts1[0]][1][lev]):.6f}")

    rows = []
    worst = 0.0
    for s in range(6):
        pts, w = site_corners[s]
        for m in range(1, 13):
            gk = [gamma_of([np.mean(T[p][m][lev]) for lev in LEVELS],
                           [np.mean(Z[p][m][lev]) for lev in LEVELS]) for p in pts]
            gam = sum(wi * g for wi, g in zip(w, gk))
            cached = num(ws.cell(row=7 + 12 * s + m - 1, column=9).value)
            rows.append(dict(site=s, month=m, gamma=gam, cached=cached, diff=gam - cached))
            worst = max(worst, abs(gam - cached))
    print(f"\n[C] lapse rate: {len(rows)} values, max|diff| = {worst:.3e} °C/km")

    # ---------- model pressure / elevation ----------
    acc = {s: {m: {"P": [], "H": []} for m in range(1, 13)} for s in range(6)}
    for msg in grib1.iter_messages(LN):
        if msg.param == 152:
            key, vals = "P", np.exp(msg.values) / 100.0
        elif msg.param == 129:
            key, vals = "H", msg.values / G
        else:
            continue
        a = vals.reshape(msg.grid.nj, msg.grid.ni)
        for s in range(6):
            acc[s][msg.month][key].append(bilinear(msg.grid, a, SITE_LAT[s], SITE_LON[s]))
    maxp = maxh = 0.0
    prow = []
    for s in range(6):
        for m in range(1, 13):
            P = float(np.mean(acc[s][m]["P"]))
            H = float(np.mean(acc[s][m]["H"]))
            cp = num(ws.cell(row=7 + 12 * s + m - 1, column=18).value)
            ch = num(ws.cell(row=7 + 12 * s + m - 1, column=19).value)
            maxp = max(maxp, abs(P - cp))
            maxh = max(maxh, abs(H - ch))
            prow.append(dict(site=s, month=m, P=P, P_cached=cp, P_diff=P - cp,
                             H=H, H_cached=ch, H_diff=H - ch))
    print(f"[C] ERA model pressure : max|diff| = {maxp:.3e} hPa")
    print(f"[C] ERA model elevation: max|diff| = {maxh:.3e} m")

    # ---------- Table 4 ----------
    gp = {}
    for msg in grib1.iter_messages(LN):
        if msg.month != 1:
            continue
        if msg.param == 152:
            key, vals = "P", np.exp(msg.values) / 100.0
        elif msg.param == 129:
            key, vals = "H", msg.values / G
        else:
            continue
        a = vals.reshape(msg.grid.nj, msg.grid.ni)
        for la in (18.910357, 17.509591):
            for lo in (108.28125, 109.6875):
                gp.setdefault((key, la, lo), []).append(bilinear(msg.grid, a, la, lo))
    print("\nTable 4 check (Jan grid points):")
    for key, expect in (("P", [1016.780749, 1010.837944, 1002.679782, 1016.767163]),
                        ("H", [6.340066, 56.510103, 120.752225, 2.363172])):
        got = [float(np.mean(gp[(key, la, lo)])) for la in (18.910357, 17.509591)
               for lo in (108.28125, 109.6875)]
        print(f"  {key}: " + " ".join(f"{v:.6f}" for v in got))
        print(f"     docx: " + " ".join(f"{v:.6f}" for v in expect))

    out = os.path.join(AUDIT_DIR, "out")
    os.makedirs(out, exist_ok=True)
    with open(os.path.join(out, "grib_gamma.csv"), "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=["site", "month", "gamma", "cached", "diff"])
        w.writeheader()
        for r in rows:
            w.writerow(r)
    with open(os.path.join(out, "grib_pe_he.csv"), "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(prow[0].keys()))
        w.writeheader()
        for r in prow:
            w.writerow(r)
    print("\nwrote grib_gamma.csv / grib_pe_he.csv")


if __name__ == "__main__":
    main()
