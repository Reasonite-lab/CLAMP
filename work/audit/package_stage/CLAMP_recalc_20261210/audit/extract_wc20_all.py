# -*- coding: utf-8 -*-
"""Extract WorldClim 2.0 tavg/prec/vapr monthly values at all matched S25 sites.

Reads each global monthly GeoTIFF once (rasterio), samples the 374 sites with
bilinear interpolation at cell centres, and saves a (3, N, 12) array to D:.
"""
import os
import csv
import zipfile
import numpy as np
import rasterio
from rasterio.windows import Window

SITES_CSV = r"C:/Users/ASUS/Documents/ChatGPT/clamp/work/audit/data/s25_sites_final.csv"
BASE = r"D:/worldclim2"
TMP = os.path.join(BASE, "tmp")
OUT = os.path.join(BASE, "wc20_sites.npz")
VARS = ["tavg", "prec", "vapr"]
RES = 1 / 120.0
LON0, LAT0 = -180.0, 90.0


def load_sites():
    rows = list(csv.DictReader(open(SITES_CSV, encoding="utf-8-sig")))
    lat = np.array([float(r["lat"]) for r in rows])
    lon = np.array([float(r["lon"]) for r in rows])
    names = [r["s25_name"] for r in rows]
    col = (lon - LON0) / RES - 0.5
    row = (LAT0 - lat) / RES - 0.5
    i0 = np.floor(col).astype(int)
    j0 = np.floor(row).astype(int)
    u = col - i0
    v = row - j0
    return names, j0, i0, u, v, lat, lon


def sample(arr, j0, i0, u, v):
    a = arr[j0, i0] * (1 - u) * (1 - v) + arr[j0, i0 + 1] * u * (1 - v) \
        + arr[j0 + 1, i0] * (1 - u) * v + arr[j0 + 1, i0 + 1] * u * v
    return a


def main():
    import sys
    todo = sys.argv[1:] or VARS
    names, j0, i0, u, v, lat, lon = load_sites()
    n = len(names)
    print("sites:", n, "vars:", todo, flush=True)
    for var in todo:
        zpath = os.path.join(BASE, var + "_30s.zip")
        if not os.path.exists(zpath):
            print("missing", zpath, flush=True)
            continue
        out = np.zeros((n, 12), dtype=np.float64)
        nout = np.zeros((n, 12), dtype=np.float64)
        fout = np.zeros((n, 12), dtype=np.float64)
        z = zipfile.ZipFile(zpath)
        tifs = sorted(x for x in z.namelist() if x.lower().endswith(".tif"))
        print(var, "members", tifs, flush=True)
        for k, name in enumerate(tifs):
            dst = os.path.join(TMP, os.path.basename(name))
            with z.open(name) as src, open(dst, "wb") as f:
                while True:
                    buf = src.read(1 << 23)
                    if not buf:
                        break
                    f.write(buf)
            vals = np.zeros(n); near = np.zeros(n); floorv = np.zeros(n)
            with rasterio.Env(GDAL_CACHEMAX=256), rasterio.open(dst) as src:
                h, w = src.height, src.width
                step = 1000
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
                        ni = ii + (uu > 0.5).astype(int); nj = jj + (vv > 0.5).astype(int)
                        near[sel] = strip[nj, ni]
                        floorv[sel] = strip[jj, ii]
                    del strip
            out[:, k] = vals
            nout[:, k] = near
            fout[:, k] = floorv
            print(f"  {var} month {k+1}: {np.round(out[:5, k], 2)}", flush=True)
            os.remove(dst)
        op = os.path.join(BASE, f"wc20_{var}.npz")
        np.savez(op, values=out, names=np.array(names), lat=lat, lon=lon)
        np.savez(os.path.join(BASE, f"wc20_{var}_nearest.npz"), values=nout, names=np.array(names))
        np.savez(os.path.join(BASE, f"wc20_{var}_floor.npz"), values=fout, names=np.array(names))
        print("saved", op, out.shape, flush=True)


if __name__ == "__main__":
    main()
