# -*- coding: utf-8 -*-
"""Full CLAMP replication of S25 (WorldClim2_GRIDMet) at the matched sites.

Pipeline:
  T_site(m) = Tavg20(site, m) - Gamma(site, m) * (h_site - h_grid) / 1000
  MAT/WMMT/CMMT from T_site
  GSP/MMGSP/3WET/3DRY from Prec20 and T_site
  RH from Vapr20 and es(T_site)
  SH with candidate site-pressure conventions
  ENTHAL from H1/10 or H2/10
"""
import os
import csv
import zipfile
import numpy as np
import rasterio

BASE = r"D:/worldclim2"
SITES = r"C:/Users/ASUS/Documents/ChatGPT/clamp/work/audit/data/s25_sites_final.csv"
ERA = os.path.join(BASE, "era40_fields.npz")
WC = os.path.join(BASE, "wc20_sites.npz")
ELEV_ZIP = os.path.join(BASE, "wc21_elev_30s.zip")
ELEV_TIF = os.path.join(BASE, "wc21_elev.tif")
RES = 1 / 120.0
G = 9.80665
RD = 287.05


def bilinear_grid(arr, lats, lons, lat, lon):
    """arr shape (nj, ni); vectorised over lat/lon arrays."""
    lat = np.asarray(lat, float); lon = np.asarray(lon, float)
    order = np.argsort(lats)
    la = np.asarray(lats, float)[order]
    lo = np.asarray(lons, float)
    j = np.clip(np.searchsorted(la, lat) - 1, 0, len(la) - 2)
    i = np.clip(np.searchsorted(lo, lon) - 1, 0, len(lo) - 2)
    v = (lat - la[j]) / (la[j + 1] - la[j])
    u = (lon - lo[i]) / (lo[i + 1] - lo[i])
    a = arr[order]
    return ((1 - u) * (1 - v) * a[j, i] + u * (1 - v) * a[j, i + 1]
            + (1 - u) * v * a[j + 1, i] + u * v * a[j + 1, i + 1])


def gaussian_lats(nj):
    x, _ = np.polynomial.legendre.leggauss(nj)
    return np.degrees(np.arcsin(x))[::-1]


def load_sites():
    rows = list(csv.DictReader(open(SITES, encoding="utf-8-sig")))
    return rows


def extract_elev(lat, lon):
    if not os.path.exists(ELEV_TIF):
        z = zipfile.ZipFile(ELEV_ZIP)
        name = next(n for n in z.namelist() if n.lower().endswith(".tif"))
        print("extracting", name, flush=True)
        with z.open(name) as src, open(ELEV_TIF, "wb") as f:
            while True:
                b = src.read(1 << 23)
                if not b:
                    break
                f.write(b)
    with rasterio.open(ELEV_TIF) as src:
        arr = src.read(1)
    col = (lon + 180.0) / RES - 0.5
    row = (90.0 - lat) / RES - 0.5
    i0 = np.floor(col).astype(int); j0 = np.floor(row).astype(int)
    u = col - i0; v = row - j0
    vals = (arr[j0, i0] * (1 - u) * (1 - v) + arr[j0, i0 + 1] * u * (1 - v)
            + arr[j0 + 1, i0] * (1 - u) * v + arr[j0 + 1, i0 + 1] * u * v)
    del arr
    return vals


def main():
    rows = load_sites()
    n = len(rows)
    lat = np.array([float(r["lat"]) for r in rows])
    lon = np.array([float(r["lon"]) for r in rows])
    hs = np.array([float(r["elev"]) for r in rows])
    s25 = {k: np.array([float(r[k]) for r in rows]) for k in
           ("MAT", "WMMT", "CMMT", "GROWSEAS", "GSP", "MMGSP", "Three_WET", "Three_DRY", "RH", "SH", "ENTHAL")}

    tavg = np.load(os.path.join(BASE, "wc20_tavg.npz"))["values"]
    prec = np.load(os.path.join(BASE, "wc20_prec.npz"))["values"]
    vapr = np.load(os.path.join(BASE, "wc20_vapr.npz"))["values"]
    tavg = np.where(tavg <= -1000, np.nan, tavg)
    prec = np.where(prec <= -1000, np.nan, prec)
    vapr = np.where(vapr <= -100, np.nan, vapr)
    e = np.load(ERA)
    gamma_f = e["gamma"]       # (12,73,144)
    P_f = e["P"]               # (12,128,256)
    H_f = e["H"]

    glat = 90.0 - 2.5 * np.arange(73)
    glon = 2.5 * np.arange(144)
    hlat = gaussian_lats(128)
    hlon = np.linspace(0, 360 - 360 / 256, 256)

    hgrid_raw = extract_elev(lat, lon)
    hgrid = np.where(hgrid_raw > -1000, hgrid_raw, hs)
    names = [r["s25_name"] for r in rows]
    hainan = np.array([("hainan" in x.lower()) or x.startswith("Baisha") or x.startswith("Wuzhishan") for x in names])
    valid = ((hgrid_raw > -1000) & np.all(np.isfinite(tavg), axis=1)
             & np.all(np.isfinite(prec), axis=1) & np.all(np.isfinite(vapr), axis=1))
    keep = valid & (~hainan)
    print("valid", int(valid.sum()), "hainan", int(hainan.sum()), "keep", int(keep.sum()), flush=True)

    gam = np.zeros((n, 12)); Psite = np.zeros((n, 12)); Hsite = np.zeros((n, 12))
    for m in range(12):
        gam[:, m] = bilinear_grid(gamma_f[m], glat, glon, lat, lon)
        Psite[:, m] = bilinear_grid(P_f[m], hlat, hlon, lat, lon)
        Hsite[:, m] = bilinear_grid(H_f[m], hlat, hlon, lat, lon)

    Tsite = tavg - gam * (hs[:, None] - hgrid[:, None]) / 1000.0
    MAT = Tsite.mean(axis=1)
    WMMT = Tsite.max(axis=1)
    CMMT = Tsite.min(axis=1)

    grow = (Tsite >= 10).sum(axis=1)
    gsp = np.where(Tsite >= 10, prec, 0).sum(axis=1) / 10.0
    mmgsp = np.where(grow > 0, gsp / np.maximum(grow, 1), np.nan)
    q3 = np.array([[(prec[i, m] + prec[i, (m + 1) % 12] + prec[i, (m + 2) % 12]) / 10.0
                    for m in range(12)] for i in range(n)])
    wet = q3.max(axis=1); dry = q3.min(axis=1)

    es = 6.112 * np.exp(17.67 * Tsite / (Tsite + 243.5))
    ev = np.minimum(10.0 * vapr, es)
    RHm = 100.0 * ev / np.maximum(es, 1e-6)
    RHm = np.where(es > 0.5, RHm, np.nan)
    RH = np.nanmean(RHm, axis=1)

    def report(name, val):
        ref = s25[name]
        diff = val - ref
        m = np.isfinite(diff) & keep
        dd = diff[m]
        print(f"{name:8s} bias {dd.mean():+9.4f}  RMSE {np.sqrt(np.mean(dd**2)):9.3f}  "
              f"n={dd.size}  |d|<0.5: {np.mean(np.abs(dd)<0.5)*100:4.0f}%  "
              f"|d|<1: {np.mean(np.abs(dd)<1)*100:4.0f}%  p95 {np.percentile(np.abs(dd),95):7.2f}", flush=True)
        idx = np.where(m)[0][np.argsort(-np.abs(dd))[:8]]
        print("   worst:", [(rows[i]["s25_name"][:22], round(float(val[i]),1), round(float(ref[i]),1)) for i in idx], flush=True)
        return diff

    print("n sites", n, flush=True)
    report("MAT", MAT); report("WMMT", WMMT); report("CMMT", CMMT)
    report("GROWSEAS", grow); report("GSP", gsp); report("MMGSP", mmgsp)
    report("Three_WET", wet); report("Three_DRY", dry); report("RH", RH)

    # SH: two pressure conventions
    Pstd = 1013.25 * (1 - 2.25577e-5 * hs) ** 5.25588
    Phyp = Psite * np.exp(-G * (hs[:, None] - Hsite) /
                          (RD * (Tsite + 273.15 + gam * (hs[:, None] - Hsite) / 2000.0)))
    for lab, P in (("std_atm", Pstd[:, None]), ("era_hyps", Phyp)):
        sh = (622.0 * ev / (P - 0.378 * ev)).mean(axis=1)
        print(f"SH[{lab}]", flush=True)
        report("SH", sh)

    # ENTHAL on the /10 scale, 2026-12-08 定案：官方口径 = H2/10（Yang 全局拟合式）
    sh_ann = (622.0 * ev / (Pstd[:, None] - 0.378 * ev)).mean(axis=1)
    enthal = (274.72806 + 1.000483 * MAT + 3.674194 * sh_ann
              + 0.00348357 * MAT * sh_ann) / 10.0
    report("ENTHAL", enthal)


if __name__ == "__main__":
    main()
