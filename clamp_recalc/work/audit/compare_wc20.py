# -*- coding: utf-8 -*-
"""Compare WorldClim 2.0 vs 2.1 base temperature and their S25 reproduction."""
import os
import numpy as np
import tifffile
import openpyxl
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import OUTDIR

SITES = [(18.742, 108.838), (18.737, 108.868), (18.723, 108.838),
         (18.717, 108.872), (18.711, 108.788), (20.002, 110.538)]
SITE_ELEV = [1143, 871, 540, 1400, 170, 7]
S25 = [19.9737, 21.0656, 22.6235, 19.1218, 24.5849, 24.2932]
LON0, LAT0, RES = 90.0, 30.0, 1 / 120.0


def wc21_monthly():
    ta = tifffile.imread(os.path.join(r"C:/Users/ASUS/Documents/ChatGPT/clamp/work/audit/data/worldclim",
                                      "tile_34_wc2.1_30s_tavg.tif"))
    el = tifffile.imread(os.path.join(r"C:/Users/ASUS/Documents/ChatGPT/clamp/work/audit/data/worldclim",
                                      "tile_34_wc2.1_30s_elev.tif"))
    out = np.zeros((len(SITES), 12))
    elevs = []
    for i, (lat, lon) in enumerate(SITES):
        x = (lon - LON0) / RES - 0.5
        y = (LAT0 - lat) / RES - 0.5
        j0 = int(np.floor(y)); i0 = int(np.floor(x)); u = x - i0; v = y - j0
        w = [(1 - u) * (1 - v), u * (1 - v), (1 - u) * v, u * v]
        for m in range(12):
            out[i, m] = (ta[j0, i0, m] * w[0] + ta[j0, i0 + 1, m] * w[1]
                         + ta[j0 + 1, i0, m] * w[2] + ta[j0 + 1, i0 + 1, m] * w[3])
        elevs.append(el[j0, i0] * w[0] + el[j0, i0 + 1] * w[1]
                     + el[j0 + 1, i0] * w[2] + el[j0 + 1, i0 + 1] * w[3])
    return out, np.array(elevs)


def gammas():
    wb = openpyxl.load_workbook(os.path.join(OUTDIR, "海南样点_CLAMP复算.xlsx"), data_only=True)
    ws = wb["逐月计算"]
    g = np.zeros((6, 12))
    for i in range(6):
        for m in range(12):
            g[i, m] = ws.cell(row=7 + 12 * i + m, column=9).value
    return g


def main():
    m21, el21 = wc21_monthly()
    d = np.load(r"D:/worldclim2/wc20_hainan.npz")
    m20 = d["monthly"]
    print("shape 2.0", m20.shape, "2.1", m21.shape)
    print(f"{'site':5} {'mean 2.0':>9} {'mean 2.1':>9} {'2.0-2.1':>8} {'MAT20':>7} {'MAT21':>7} {'S25':>7} {'S25-MAT20':>10} {'S25-MAT21':>10}")
    g = gammas()
    res20, res21 = [], []
    for i in range(6):
        dh = SITE_ELEV[i] - el21[i]
        mat20 = m20[i].mean() - g[i].mean() * dh / 1000.0
        mat21 = m21[i].mean() - g[i].mean() * dh / 1000.0
        res20.append(S25[i] - mat20)
        res21.append(S25[i] - mat21)
        print(f"{i+1:5d} {m20[i].mean():9.4f} {m21[i].mean():9.4f} {m20[i].mean()-m21[i].mean():+8.4f} "
              f"{mat20:7.3f} {mat21:7.3f} {S25[i]:7.3f} {S25[i]-mat20:+10.3f} {S25[i]-mat21:+10.3f}")
    for lab, r in (("WC2.0", np.array(res20)), ("WC2.1", np.array(res21))):
        print(f"{lab}: bias {r.mean():+.3f}  RMSE {np.sqrt(np.mean(r**2)):.3f}  residuals {[round(x,2) for x in r]}")


if __name__ == "__main__":
    main()
