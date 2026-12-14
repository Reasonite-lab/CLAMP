# -*- coding: utf-8 -*-
"""Numbers for the error-budget report (ASCII output)."""
import csv
import os
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")

# |dh| stats
rows = list(csv.DictReader(open(os.path.join(HERE, "data", "s25_sites_final.csv"), encoding="utf-8-sig")))
strat = list(csv.DictReader(open(os.path.join(OUT, "s25_temperature_strategy.csv"), encoding="utf-8-sig")))
perm = np.load(r"D:/worldclim2/s25_perm_block.npz")["perm"].astype(int)
hs = np.array([float(r["elev"]) for r in rows])[perm]
hg = np.array([float(r["grid_elev"]) for r in strat])
dh = hs - hg
valid = np.array([int(r["valid"]) for r in strat]) == 1
adh = np.abs(dh[valid])
print("|dh| m: p50 %.1f p75 %.1f p90 %.1f p95 %.1f p99 %.1f max %.1f" %
      tuple(np.percentile(adh, [50, 75, 90, 95, 99, 100])))
print("count |dh|>100m %d, >300m %d, >500m %d of %d" %
      ((adh > 100).sum(), (adh > 300).sum(), (adh > 500).sum(), adh.size))
print("dh m: p5 %.1f p25 %.1f p50 %.1f p75 %.1f p95 %.1f" %
      tuple(np.percentile(dh[valid], [5, 25, 50, 75, 95])))

# Hainan diff table
pred = list(csv.DictReader(open(os.path.join(OUT, "s25_predictions.csv"), encoding="utf-8-sig")))
VARS = ["MAT", "WMMT", "CMMT", "GROWSEAS", "GSP", "MMGSP", "Three_WET", "Three_DRY", "RH", "SH", "ENTHAL"]
hidx = [102, 103, 104, 105, 106, 107]
print("\nHainan diffs (pred - S25):")
print("idx  " + "  ".join(f"{v[:8]:>9s}" for v in VARS))
for i in hidx:
    r = pred[i]
    print(f"{i:3d}  " + "  ".join(f"{float(r['diff_' + v]):+9.3f}" for v in VARS))

# shares
shift = {r["variable"]: r for r in csv.DictReader(open(os.path.join(OUT, "s25_temperature_shift.csv"), encoding="utf-8-sig"))}
print("\ntemperature-shift share (delta/RMSE):")
for v in VARS:
    r = shift[v]
    print(f"  {v:9s} {float(r['delta_rmse']) / float(r['rmse_base']) * 100:6.1f}%")
