# -*- coding: utf-8 -*-
"""Extract the Hainan window from the WorldClim 2.0 global tavg_30s.zip,
then compare WorldClim 2.0 vs 2.1 and against S25 (WorldClim2_GRIDMet).
"""
import os
import zipfile
import numpy as np
import rasterio
from rasterio.windows import Window

ZIP = r"D:/worldclim2/tavg_30s.zip"
TMP = r"D:/worldclim2/tmp"
OUT = r"D:/worldclim2/wc20_hainan.npz"
SITES = [(18.742, 108.838), (18.737, 108.868), (18.723, 108.838),
         (18.717, 108.872), (18.711, 108.788), (20.002, 110.538)]
LAT_MIN, LAT_MAX = 17.0, 22.0
LON_MIN, LON_MAX = 107.0, 112.0


def hainan_window(path):
    with rasterio.open(path) as src:
        r0, c0 = src.index(LON_MIN, LAT_MAX)   # top-left
        r1, c1 = src.index(LON_MAX, LAT_MIN)   # bottom-right
        win = Window(c0, r0, c1 - c0 + 2, r1 - r0 + 2)
        arr = src.read(1, window=win)
        tf = src.window_transform(win)
    return arr, tf


def bilinear(arr, tf, lat, lon):
    # pixel centers
    col = (lon - tf.c) / tf.a - 0.5
    row = (lat - tf.f) / tf.e - 0.5
    j0 = int(np.floor(row)); i0 = int(np.floor(col))
    v = row - j0; u = col - i0
    return ((1 - u) * (1 - v) * arr[j0, i0] + u * (1 - v) * arr[j0, i0 + 1]
            + (1 - u) * v * arr[j0 + 1, i0] + u * v * arr[j0 + 1, i0 + 1])


def main():
    os.makedirs(TMP, exist_ok=True)
    z = zipfile.ZipFile(ZIP)
    tifs = sorted(n for n in z.namelist() if n.lower().endswith(".tif"))
    print("members:", tifs, flush=True)
    monthly = {i: [] for i in range(len(SITES))}
    for k, name in enumerate(tifs):
        dst = os.path.join(TMP, os.path.basename(name))
        with z.open(name) as src, open(dst, "wb") as f:
            while True:
                buf = src.read(1 << 22)
                if not buf:
                    break
                f.write(buf)
        arr, tf = hainan_window(dst)
        for i, (lat, lon) in enumerate(SITES):
            monthly[i].append(float(bilinear(arr, tf, lat, lon)))
        print(f"month {k+1}: {[round(monthly[i][-1],3) for i in range(len(SITES))]}", flush=True)
        os.remove(dst)
    np.savez(OUT, monthly=np.array([monthly[i] for i in range(len(SITES))]))
    print("saved", OUT, flush=True)


if __name__ == "__main__":
    main()
