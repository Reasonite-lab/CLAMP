# -*- coding: utf-8 -*-
"""Quick inspection of the generated outputs (read-only)."""
import csv
import os
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")

# Excel sheets
from openpyxl import load_workbook
xls = os.path.join(HERE, "..", "..", "outputs", "clamp_hainan", "S25复刻_预测vs实测.xlsx")
wb = load_workbook(xls, read_only=True)
print("sheets:", wb.sheetnames)
for name in wb.sheetnames:
    ws = wb[name]
    print(f"  {name}: {ws.max_row} rows x {ws.max_column} cols")
ws = wb["per_station"]
for i, row in enumerate(ws.iter_rows(min_row=1, max_row=3, values_only=True)):
    print("  per_station", i, row[:8])
wb.close()

# 2 extra probe stations
z = np.load(r"D:/worldclim2/pixel_probe.npz")
target = z["target"]; bil = z["gsp20_bil"][:, 5, 5]
rows = list(csv.DictReader(open(os.path.join(HERE, "data", "s25_sites_final.csv"), encoding="utf-8-sig")))
strat = list(csv.DictReader(open(os.path.join(OUT, "s25_temperature_strategy.csv"), encoding="utf-8-sig")))
valid = (np.array([int(r["valid"]) for r in strat]) == 1)
fin = np.isfinite(bil)
extra = np.where(fin & ~valid)[0]
print("\nextra finite-not-valid:", extra.tolist())
for i in extra:
    print("  ", i, rows[i]["s25_name"], "target", target[i], "probe", bil[i], "diff", bil[i] - target[i])
print("probe all RMSE", np.sqrt(np.nanmean((bil - target) ** 2)),
      "valid RMSE", np.sqrt(np.nanmean((bil[valid] - target[valid]) ** 2)))

# worst stations
for v in ("GSP", "RH", "MAT", "SH", "ENTHAL", "Three_WET"):
    rows_p = list(csv.DictReader(open(os.path.join(OUT, "s25_predictions.csv"), encoding="utf-8-sig")))
    rec = [(abs(float(r[f"diff_{v}"])), r["s25_name"], float(r[f"pred_{v}"]), float(r[f"s25_{v}"]))
           for r in rows_p if r["valid"] == "1" and r[f"diff_{v}"] != ""]
    rec.sort(reverse=True)
    print(f"\n{v} worst:")
    for d, n, p, s in rec[:6]:
        print(f"   {d:9.3f}  {n[:36]:36s} pred {p:9.3f} s25 {s:9.3f}")

# fixed gamma value
def bilinear_grid(arr, lats, lons, lat, lon):
    lat = np.asarray(lat, float); lon = np.asarray(lon, float)
    order = np.argsort(lats); la = np.asarray(lats, float)[order]; lo = np.asarray(lons, float)
    j = np.clip(np.searchsorted(la, lat) - 1, 0, len(la) - 2)
    i = np.clip(np.searchsorted(lo, lon) - 1, 0, len(lo) - 2)
    v = (lat - la[j]) / (la[j + 1] - la[j]); u = (lon - lo[i]) / (lo[i + 1] - lo[i])
    a = arr[order]
    return ((1 - u) * (1 - v) * a[j, i] + u * (1 - v) * a[j, i + 1]
            + (1 - u) * v * a[j + 1, i] + u * v * a[j + 1, i + 1])

perm = np.load(r"D:/worldclim2/s25_perm_block.npz")["perm"].astype(int)
lat = np.array([float(r["lat"]) for r in rows])[perm]
lon = np.array([float(r["lon"]) for r in rows])[perm]
hs = np.array([float(r["elev"]) for r in rows])[perm]
hg = np.array([float(r["grid_elev"]) for r in strat])
dh = (hs - hg) / 1000.0
tavg = np.load(r"D:/worldclim2/wc20_tavg.npz")["values"][perm]
era = np.load(r"D:/worldclim2/era40_fields.npz")
glat = 90 - 2.5 * np.arange(73); glon = 2.5 * np.arange(144)
gam = np.column_stack([bilinear_grid(era["gamma"][m], glat, glon, lat, lon) for m in range(12)])
mat = np.array([float(r["MAT"]) for r in rows])
base = tavg.mean(1)
gf = np.sum(dh[valid] * (base[valid] - mat[valid])) / np.sum(dh[valid] ** 2)
print("\nfixed gamma (K/km, equivalent)", -gf)
print("dh stats m:", np.percentile(hs - hg, [5, 25, 50, 75, 95]))
