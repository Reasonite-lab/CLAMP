# -*- coding: utf-8 -*-
"""Build monthly ERA-40 fields needed for the CLAMP replication:
  * lapse rate Gamma (12, 73, 144) from T/Z at 925/850/700 hPa (2.5 deg)
  * model-level surface pressure P (12, 128, 256) and elevation H (12, 128, 256)
"""
import os
import sys
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import OUTDIR
import grib1

TZ = os.path.join(OUTDIR, "ERA40_1970-2000_T_Z_925-850-700hPa.grib")
LN = os.path.join(OUTDIR, "ERA40_1970-2000_LNSP_ZS.grib")
OUT = r"D:/worldclim2/era40_fields.npz"
LEVELS = (925, 850, 700)
G = 9.80665


def main():
    # ---- T/Z on 2.5 deg ----
    Tsum = np.zeros((12, 3, 73, 144))
    Zsum = np.zeros((12, 3, 73, 144))
    cntT = np.zeros((12, 3)); cntZ = np.zeros((12, 3))
    first = None
    for m in grib1.iter_messages(TZ):
        if m.level not in LEVELS or m.param not in (129, 130):
            continue
        first = m.grid
        li = LEVELS.index(m.level)
        mi = m.month - 1
        a = m.values.reshape(m.grid.nj, m.grid.ni)
        if m.param == 130:
            Tsum[mi, li] += a; cntT[mi, li] += 1
        else:
            Zsum[mi, li] += a; cntZ[mi, li] += 1
    T = Tsum / cntT[:, :, None, None]
    Z = Zsum / cntZ[:, :, None, None]
    z = Z / G
    zb = z.mean(axis=1, keepdims=True)
    tb = T.mean(axis=1, keepdims=True)
    num = ((z - zb) * (T - tb)).sum(axis=1)
    den = ((z - zb) ** 2).sum(axis=1)
    gamma = -num / den * 1000.0
    print("Gamma range", np.nanmin(gamma), np.nanmax(gamma))

    # ---- LNSP/ZS on Gaussian grid ----
    Psum = np.zeros((12, 128, 256))
    Hsum = np.zeros((12, 128, 256))
    cntP = np.zeros(12); cntH = np.zeros(12)
    for m in grib1.iter_messages(LN):
        mi = m.month - 1
        if m.param == 152:
            Psum[mi] += (np.exp(m.values) / 100.0).reshape(m.grid.nj, m.grid.ni); cntP[mi] += 1
        elif m.param == 129:
            Hsum[mi] += (m.values / G).reshape(m.grid.nj, m.grid.ni); cntH[mi] += 1
    P = Psum / cntP[:, None, None]
    H = Hsum / cntH[:, None, None]
    print("P range", P.min(), P.max(), "H range", H.min(), H.max())

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    np.savez(OUT, gamma=gamma, P=P, H=H,
             lat_lon=np.array([first.lats[0], first.lats[-1], first.lons[0], first.lons[-1]]))
    print("saved", OUT, gamma.shape, P.shape)


if __name__ == "__main__":
    main()
