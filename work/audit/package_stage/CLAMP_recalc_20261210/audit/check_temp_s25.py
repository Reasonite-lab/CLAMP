# -*- coding: utf-8 -*-
"""Temperature-only validation of the S25 replication (WorldClim 2.0 + ERA-40)."""
import os
import csv
import zipfile
import numpy as np
import rasterio
from rasterio.windows import Window

BASE = r"D:/worldclim2"
SITES = r"C:/Users/ASUS/Documents/ChatGPT/clamp/work/audit/data/s25_sites_index.csv"
ELEV_ZIP = os.path.join(BASE, "wc21_elev_30s.zip")
ELEV_TIF = os.path.join(BASE, "wc21_elev.tif")
RES = 1 / 120.0


def ensure_elev():
    if os.path.exists(ELEV_TIF):
        return ELEV_TIF
    z = zipfile.ZipFile(ELEV_ZIP)
    name = next(n for n in z.namelist() if n.lower().endswith(".tif"))
    print("extracting", name, flush=True)
    with z.open(name) as src, open(ELEV_TIF, "wb") as f:
        while True:
            b = src.read(1 << 23)
            if not b:
                break
            f.write(b)
    return ELEV_TIF


def sample_tif(path, lat, lon, step=1000):
    n = len(lat)
    col = (lon + 180.0) / RES - 0.5
    row = (90.0 - lat) / RES - 0.5
    i0 = np.floor(col).astype(int); j0 = np.floor(row).astype(int)
    u = col - i0; v = row - j0
    vals = np.zeros(n)
    with rasterio.Env(GDAL_CACHEMAX=256), rasterio.open(path) as src:
        h, w = src.height, src.width
        for r0 in range(0, h, step):
            r1 = min(r0 + step, h)
            strip = src.read(1, window=Window(0, r0, w, min(r1 + 1, h) - r0))
            sel = np.where((j0 >= r0) & (j0 < r1))[0]
            if len(sel):
                jj = j0[sel] - r0; ii = i0[sel]; uu = u[sel]; vv = v[sel]
                vals[sel] = (strip[jj, ii] * (1 - uu) * (1 - vv)
                             + strip[jj, ii + 1] * uu * (1 - vv)
                             + strip[jj + 1, ii] * (1 - uu) * vv
                             + strip[jj + 1, ii + 1] * uu * vv)
            del strip
    return vals


def bilinear_field(arr, lats, lons, lat, lon):
    order = np.argsort(lats)
    la = np.asarray(lats)[order]; lo = np.asarray(lons, float)
    j = int(np.searchsorted(la, lat) - 1); j = max(0, min(j, len(la) - 2))
    i = int(np.searchsorted(lo, lon) - 1); i = max(0, min(i, len(lo) - 2))
    v = (lat - la[j]) / (la[j + 1] - la[j]); u = (lon - lo[i]) / (lo[i + 1] - lo[i])
    a = arr[order]
    return (1 - u) * (1 - v) * a[j, i] + u * (1 - v) * a[j, i + 1] + (1 - u) * v * a[j + 1, i] + u * v * a[j + 1, i + 1]


def main():
    rows = list(csv.DictReader(open(SITES, encoding="utf-8-sig")))
    n = len(rows)
    lat = np.array([float(r["lat"]) for r in rows])
    lon = np.array([float(r["lon"]) for r in rows])
    hs = np.array([float(r["elev"]) for r in rows])
    mat = np.array([float(r["MAT"]) for r in rows])
    wmmt = np.array([float(r["WMMT"]) for r in rows])
    cmmt = np.array([float(r["CMMT"]) for r in rows])

    tavg = np.load(os.path.join(BASE, "wc20_tavg.npz"))["values"]
    e = np.load(os.path.join(BASE, "era40_fields.npz"))
    gamma_f = e["gamma"]
    glat = 90.0 - 2.5 * np.arange(73); glon = 2.5 * np.arange(144)
    hgrid_raw = sample_tif(ensure_elev(), lat, lon)
    valid = hgrid_raw > -1000
    hgrid = np.where(valid, hgrid_raw, hs)
    gam = np.array([[bilinear_field(gamma_f[m], glat, glon, lat[i], lon[i]) for m in range(12)] for i in range(n)])
    Tsite = tavg - gam * (hs[:, None] - hgrid[:, None]) / 1000.0
    names = [r["s25_name"] for r in rows]
    hainan = np.array([("hainan" in x.lower()) or x.startswith("Baisha") or x.startswith("Wuzhishan") for x in names])
    okbase = valid & (~hainan)
    print("excluded: coastal", int((~valid).sum()), "hainan", int(hainan.sum()), "kept", int(okbase.sum()), flush=True)
    for name, val, ref in (("MAT", Tsite.mean(1), mat), ("WMMT", Tsite.max(1), wmmt), ("CMMT", Tsite.min(1), cmmt)):
        d = val - ref
        ok = np.isfinite(d) & okbase
        print(f"{name:5s} n={ok.sum()} bias {d[ok].mean():+8.3f} RMSE {np.sqrt(np.mean(d[ok]**2)):7.3f} "
              f"median {np.median(d[ok]):+7.3f} max|d| {np.abs(d[ok]).max():7.2f}", flush=True)
        idx = np.argsort(-np.abs(d))[:10]
        print("   worst:", [(rows[i]["s25_name"][:24], round(float(val[i]),2), round(float(ref[i]),2)) for i in idx], flush=True)


if __name__ == "__main__":
    main()
