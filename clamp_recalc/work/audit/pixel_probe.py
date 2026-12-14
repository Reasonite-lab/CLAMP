# -*- coding: utf-8 -*-
"""Pixel-level probe: can the S25 GSP be reproduced by a different pixel/rule?

For each of the 378 S25 rows:
  target = S25 GSP (sites_final row i)
  coordinates = sites_final row perm[i] (the site the S25 values belong to)
  search dx,dy in [-5,5] pixels, rules bilinear / nearest / floor
  2.0 data: /vsizip/ worldclim 2.0 prec_30s.zip (12 monthly bands)
  2.1 data: tile_34_prec21.tif (Hainan only)
Outputs: work/audit/out/pixel_probe.csv, D:/worldclim2/pixel_probe.npz
"""
import csv
import os
import zipfile
import numpy as np
import rasterio
from rasterio.windows import Window

BASE = r"D:/worldclim2"
SITES = r"C:/Users/ASUS/Documents/ChatGPT/clamp/clamp_recalc/work/audit/data/s25_sites_final.csv"
ZIP = os.path.join(BASE, "prec_30s.zip")
TILE21 = os.path.join(BASE, "tile_34_prec21.tif")
OUT_CSV = r"C:/Users/ASUS/Documents/ChatGPT/clamp/clamp_recalc/work/audit/out/pixel_probe.csv"
OUT_NPZ = os.path.join(BASE, "pixel_probe.npz")

LON0, LAT0, RES = -180.0, 90.0, 1 / 120.0
DX = list(range(-5, 6))


def norm_site_coords(rows, perm):
    lat = np.array([float(r["lat"]) for r in rows])[perm]
    lon = np.array([float(r["lon"]) for r in rows])[perm]
    return lat, lon


def site_frac(lat, lon, lon0, lat0):
    col = (lon - lon0) / RES - 0.5
    row = (lat0 - lat) / RES - 0.5
    return col, row


def window_and_offsets(arr, col, row, i0, j0, dxs, dys):
    """Return dict rule -> (ndx, ndy) array of GSP? No: monthly values.

    For a site with fractional pixel coords (col,row), build a 13x13 window and
    return arrays (len(dys), len(dxs)) for bilinear / nearest / floor at offsets.
    """
    h, w = arr.shape
    jw0 = max(0, j0 - 6); jw1 = min(h, j0 + 7)
    iw0 = max(0, i0 - 6); iw1 = min(w, i0 + 7)
    win = arr[jw0:jw1, iw0:iw1].astype(np.float32)
    win = np.where(win <= -1000, np.nan, win)
    bil = np.full((len(dys), len(dxs)), np.nan, np.float32)
    near = np.full_like(bil, np.nan)
    floor = np.full_like(bil, np.nan)
    for a, dy in enumerate(dys):
        for b, dx in enumerate(dxs):
            c = col + dx; r = row + dy
            i = int(np.floor(c)); j = int(np.floor(r))
            u = c - i; v = r - j
            if jw0 <= j and j + 1 < jw1 and iw0 <= i and i + 1 < iw1:
                jj = j - jw0; ii = i - iw0
                bil[a, b] = (win[jj, ii] * (1 - u) * (1 - v)
                             + win[jj, ii + 1] * u * (1 - v)
                             + win[jj + 1, ii] * (1 - u) * v
                             + win[jj + 1, ii + 1] * u * v)
            jn = int(np.floor(r + 0.5)); inn = int(np.floor(c + 0.5))
            if jw0 <= jn < jw1 and iw0 <= inn < iw1:
                near[a, b] = win[jn - jw0, inn - iw0]
            if jw0 <= j < jw1 and iw0 <= i < iw1:
                floor[a, b] = win[j - jw0, i - iw0]
    return bil, near, floor


def main():
    rows = list(csv.DictReader(open(SITES, encoding="utf-8-sig")))
    n = len(rows)
    perm = np.load(os.path.join(BASE, "s25_perm_block.npz"))["perm"]
    perm = np.asarray(perm, dtype=int)
    lat, lon = norm_site_coords(rows, perm)
    target = np.array([float(r["GSP"]) for r in rows])
    names = [r["s25_name"] for r in rows]
    site_names = [rows[perm[i]]["plants_name"] for i in range(n)]

    # growing-season mask from T_site at the mapped site (perm[i])
    tavg = np.load(os.path.join(BASE, "wc20_tavg.npz"))["values"][perm]
    tavg = np.where(tavg <= -1000, np.nan, tavg)
    era = np.load(os.path.join(BASE, "era40_fields.npz"))
    gam_f = era["gamma"]
    glat = 90.0 - 2.5 * np.arange(73)
    glon = 2.5 * np.arange(144)
    elev = np.load(os.path.join(BASE, "wc20_tavg.npz"))
    # elevations: use the site table (name-matched) at perm rows
    hs = np.array([float(rows[perm[i]]["elev"]) for i in range(n)])
    hg = hs.copy()  # fallback; refined by grid elevation below
    from compare_s25_all import bilinear_grid, extract_elev
    hraw = extract_elev(lat, lon)
    hg = np.where(hraw > -1000, hraw, hs)
    gam = np.array([bilinear_grid(gam_f[m], glat, glon, lat, lon) for m in range(12)]).T
    Tsite = tavg - gam * (hs[:, None] - hg[:, None]) / 1000.0
    mask = Tsite >= 10.0
    expect = mask.sum(1).astype(np.int16)
    print("growing months", expect.min(), expect.max(), flush=True)

    # 2.0 monthly accumulation
    gsp = {k: np.zeros((n, 11, 11), np.float64) for k in ("bil", "near", "floor")}
    cnt = {k: np.zeros((n, 11, 11), np.int16) for k in ("bil", "near", "floor")}
    cols = np.zeros(n); rws = np.zeros(n)
    for i in range(n):
        cols[i], rws[i] = site_frac(lat[i], lon[i], LON0, LAT0)
    i0 = np.floor(cols).astype(int); j0 = np.floor(rws).astype(int)

    z = zipfile.ZipFile(ZIP)
    members = sorted(x for x in z.namelist() if x.lower().endswith(".tif"))
    z.close()
    print("months", len(members), flush=True)
    for mi, name in enumerate(members):
        path = "/vsizip/" + ZIP + "/" + name
        with rasterio.Env(GDAL_CACHEMAX=256), rasterio.open(path) as src:
            arr = src.read(1)
        for i in range(n):
            b, nr, fl = window_and_offsets(arr, cols[i], rws[i], i0[i], j0[i], DX, DX)
            m_mask = mask[i, mi]
            if m_mask:
                gsp["bil"][i] += np.nan_to_num(b, nan=0.0); cnt["bil"][i] += np.isfinite(b)
                gsp["near"][i] += np.nan_to_num(nr, nan=0.0); cnt["near"][i] += np.isfinite(nr)
                gsp["floor"][i] += np.nan_to_num(fl, nan=0.0); cnt["floor"][i] += np.isfinite(fl)
        print(f"  month {mi+1}/{len(members)}", flush=True)
        del arr

    for k in gsp:
        gsp[k] /= 10.0   # mm -> cm
        gsp[k][cnt[k] < expect[:, None, None]] = np.nan

    # 2.1 Hainan comparison
    hainan = np.arange(102, 108)
    lat21 = lat[hainan]; lon21 = lon[hainan]
    g21 = {k: np.zeros((len(hainan), 11, 11), np.float64) for k in ("bil", "near", "floor")}
    c21 = {k: np.zeros((len(hainan), 11, 11), np.int16) for k in ("bil", "near", "floor")}
    import tifffile
    tile = tifffile.imread(TILE21)  # (3600,3600,12)
    for a, i in enumerate(hainan):
        c, r = site_frac(lat[i], lon[i], 90.0, 30.0)
        ci, cj = int(np.floor(c)), int(np.floor(r))
        for m in range(12):
            b, nr, fl = window_and_offsets(tile[:, :, m], c, r, ci, cj, DX, DX)
            if mask[hainan[a], m]:
                g21["bil"][a] += np.nan_to_num(b, nan=0.0); c21["bil"][a] += np.isfinite(b)
                g21["near"][a] += np.nan_to_num(nr, nan=0.0); c21["near"][a] += np.isfinite(nr)
                g21["floor"][a] += np.nan_to_num(fl, nan=0.0); c21["floor"][a] += np.isfinite(fl)
    for k in g21:
        g21[k] /= 10.0
        g21[k][c21[k] < expect[hainan][:, None, None]] = np.nan

    np.savez(OUT_NPZ, gsp20_bil=gsp["bil"].astype(np.float32),
             gsp20_near=gsp["near"].astype(np.float32),
             gsp20_floor=gsp["floor"].astype(np.float32),
             gsp21_bil=g21["bil"].astype(np.float32),
             gsp21_near=g21["near"].astype(np.float32),
             gsp21_floor=g21["floor"].astype(np.float32),
             hainan=hainan, target=target, names=np.array(names),
             site_names=np.array(site_names), lat=lat, lon=lon, perm=perm)

    # CSV: best offset per rule
    os.makedirs(os.path.dirname(OUT_CSV), exist_ok=True)
    cols_out = ["idx", "s25_name", "site_name", "lat", "lon", "s25_gsp"]
    for k in ("bil", "near", "floor"):
        cols_out += [f"{k}_dx", f"{k}_dy", f"{k}_gsp", f"{k}_diff", f"{k}_hit"]
    with open(OUT_CSV, "w", newline="", encoding="utf-8-sig") as fp:
        w = csv.DictWriter(fp, fieldnames=cols_out)
        w.writeheader()
        for i in range(n):
            row = dict(idx=i, s25_name=names[i], site_name=site_names[i],
                       lat=round(float(lat[i]), 4), lon=round(float(lon[i]), 4),
                       s25_gsp=target[i])
            for k in ("bil", "near", "floor"):
                a = gsp[k][i]
                d = np.abs(a - target[i])
                a_idx = np.unravel_index(np.nanargmin(d), d.shape)
                bd = a[a_idx]
                row[f"{k}_dx"] = DX[a_idx[1]]
                row[f"{k}_dy"] = DX[a_idx[0]]
                row[f"{k}_gsp"] = round(float(bd), 4)
                row[f"{k}_diff"] = round(float(bd - target[i]), 4)
                row[f"{k}_hit"] = int(abs(bd - target[i]) < 0.01)
            w.writerow(row)

    # stats
    print("== hit rates (|diff|<0.01) ==")
    for k in ("bil", "near", "floor"):
        best = np.array([np.nanmin(np.abs(gsp[k][i] - target[i])) for i in range(n)])
        hit = best < 0.01
        print(f"{k}: {hit.sum()}/{n} ({hit.mean()*100:.1f}%)")
        # offset histogram of hits
        if hit.any():
            dxs, dys = [], []
            for i in np.where(hit)[0]:
                d = np.abs(gsp[k][i] - target[i])
                a = np.unravel_index(np.nanargmin(d), d.shape)
                dxs.append(DX[a[1]]); dys.append(DX[a[0]])
            from collections import Counter
            print("  offsets", Counter(zip(dxs, dys)).most_common(6))
    print("== Hainan 2.1 ==")
    for a, i in enumerate(hainan):
        best = min(np.nanmin(np.abs(g21[k][a] - target[i])) for k in g21)
        print(f"  row {i} {names[i][:24]:24s} target {target[i]:8.3f} best2.1 {best:6.3f} "
              f"bil0 {g21['bil'][a][5,5]:8.3f} near0 {g21['near'][a][5,5]:8.3f} floor0 {g21['floor'][a][5,5]:8.3f}")


if __name__ == "__main__":
    main()
