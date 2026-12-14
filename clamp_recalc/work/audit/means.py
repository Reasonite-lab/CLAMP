# -*- coding: utf-8 -*-
"""Mean predictions vs S25 (ASCII output)."""
import csv
import os
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
rows = list(csv.DictReader(open(os.path.join(HERE, "out", "s25_predictions.csv"), encoding="utf-8-sig")))
VARS = ["MAT", "WMMT", "CMMT", "GROWSEAS", "GSP", "MMGSP", "Three_WET", "Three_DRY", "RH", "SH", "ENTHAL"]
valid = [r for r in rows if r["valid"] == "1"]
print("n", len(valid))
for v in VARS:
    p = np.array([float(r["pred_" + v]) for r in valid])
    s = np.array([float(r["s25_" + v]) for r in valid])
    print(f"{v:9s} pred_mean {p.mean():10.3f}  s25_mean {s.mean():10.3f}  diff {p.mean()-s.mean():+8.3f}")
