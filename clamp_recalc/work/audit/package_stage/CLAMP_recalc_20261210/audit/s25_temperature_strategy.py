# -*- coding: utf-8 -*-
"""Compare empirical S25 temperature lapse-rate strategies.

The published S25 MAT is compared with WorldClim 2.0 monthly temperature
after the established block permutation.  The script reports in-sample
metrics and leave-one-out predictions for the temperature-only models.
"""
import csv
import os
import sys

import numpy as np
from scipy.optimize import least_squares

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from compare_s25_all import bilinear_grid, extract_elev


BASE = r"D:/worldclim2"
SITES = r"C:/Users/ASUS/Documents/ChatGPT/clamp/work/audit/data/s25_sites_final.csv"
OUT = r"C:/Users/ASUS/Documents/ChatGPT/clamp/work/audit/out/s25_temperature_strategy.csv"


def load_inputs():
    rows = list(csv.DictReader(open(SITES, encoding="utf-8-sig")))
    perm = np.load(os.path.join(BASE, "s25_perm_block.npz"))["perm"]
    lat = np.array([float(r["lat"]) for r in rows])[perm]
    lon = np.array([float(r["lon"]) for r in rows])[perm]
    hs = np.array([float(r["elev"]) for r in rows])[perm]
    mat_ref = np.array([float(r["MAT"]) for r in rows])
    tavg = np.load(os.path.join(BASE, "wc20_tavg.npz"))["values"][perm]
    era = np.load(os.path.join(BASE, "era40_fields.npz"))
    glat = 90.0 - 2.5 * np.arange(73)
    glon = 2.5 * np.arange(144)
    gam = np.array([bilinear_grid(era["gamma"][m], glat, glon, lat, lon)
                    for m in range(12)]).T
    hraw = extract_elev(lat, lon)
    hgrid = np.where(hraw > -1000, hraw, hs)
    valid = ((hraw > -1000) & np.all(np.isfinite(tavg), axis=1)
             & np.isfinite(mat_ref))
    return rows, perm, hs, hgrid, tavg, gam, mat_ref, valid


def fit_linear(dh, target, base=None):
    """Fit target = base + intercept + slope * dh_km."""
    if base is None:
        base = np.zeros_like(target)
    x = np.column_stack([np.ones_like(dh), dh])
    coef = np.linalg.lstsq(x, target - base, rcond=None)[0]
    return coef


def metrics(pred, target, valid):
    d = pred[valid] - target[valid]
    return float(d.mean()), float(np.sqrt(np.mean(d * d))), int(d.size)


def main():
    rows, perm, hs, hgrid, tavg, gam, target, valid = load_inputs()
    dh = (hs - hgrid) / 1000.0
    base_era = np.mean(tavg - gam * dh[:, None], axis=1)
    base_era_month = np.mean(tavg, axis=1)
    gamma_era = np.mean(gam, axis=1)

    # Models are written as MAT = mean(Tavg) + b - gamma * delta_h.
    coefs = {}
    gamma_fixed = np.sum(dh[valid] * (base_era_month[valid] - target[valid])) \
        / np.sum(dh[valid] * dh[valid])
    coefs["fixed_gamma"] = np.array([0.0, -gamma_fixed])
    x = np.column_stack([np.ones(valid.sum()), dh[valid]])
    coefs["fixed_gamma_plus_offset"] = np.linalg.lstsq(
        x, target[valid] - base_era_month[valid], rcond=None)[0]
    # Fit a scale on the monthly ERA-40 lapse-rate field and a global offset.
    # The slope feature is the ERA-40-corrected minus uncorrected MAT.
    era_effect = np.mean(-gam * dh[:, None], axis=1)
    x = np.column_stack([np.ones(valid.sum()), era_effect[valid]])
    coefs["era_scale_plus_offset"] = np.linalg.lstsq(
        x, target[valid] - base_era_month[valid], rcond=None)[0]

    pred = {}
    pred["ERA40_monthly"] = base_era
    pred["fixed_gamma"] = base_era_month - gamma_fixed * dh
    b, slope = coefs["fixed_gamma_plus_offset"]
    pred["fixed_gamma_plus_offset"] = base_era_month + b + slope * dh
    b, scale = coefs["era_scale_plus_offset"]
    pred["ERA40_scale_plus_offset"] = base_era_month + b + scale * era_effect

    # Jointly fit MAT, WMMT and CMMT.  This keeps the monthly ERA-40 shape
    # available while allowing the S25 temperature table to determine its
    # overall lapse strength and a small temperature offset.
    ref_three = np.column_stack([
        target,
        np.array([float(r["WMMT"]) for r in rows]),
        np.array([float(r["CMMT"]) for r in rows]),
    ])
    metric_scale = np.array([0.70, 0.95, 0.92])

    def three_metrics(params):
        offset, era_scale, gamma_offset = params
        temp = tavg + offset - (era_scale * gam + gamma_offset) * dh[:, None]
        return np.column_stack([temp.mean(axis=1), temp.max(axis=1), temp.min(axis=1)])

    def joint_residual(params, mask):
        return (((three_metrics(params) - ref_three) / metric_scale)[mask]).ravel()

    joint = least_squares(
        lambda p: joint_residual(p, valid),
        x0=[0.08, 0.04, 1.4],
        bounds=([-3.0, -3.0, -10.0], [3.0, 3.0, 10.0]),
    )
    pred_three = three_metrics(joint.x)
    print("joint MAT/WMMT/CMMT offset, ERA scale, gamma offset", joint.x)
    for j, name in enumerate(("MAT", "WMMT", "CMMT")):
        d = pred_three[valid, j] - ref_three[valid, j]
        print(f"joint {name:5s} bias {d.mean():+.4f} RMSE {np.sqrt(np.mean(d * d)):.4f}")

    joint_loo = np.full_like(ref_three, np.nan)
    joint_params = []
    for i in np.where(valid)[0]:
        train = valid.copy()
        train[i] = False
        fit = least_squares(
            lambda p: joint_residual(p, train),
            x0=joint.x,
            bounds=([-3.0, -3.0, -10.0], [3.0, 3.0, 10.0]),
        )
        joint_loo[i] = three_metrics(fit.x)[i]
        joint_params.append(fit.x)
    joint_params = np.array(joint_params)
    for j, name in enumerate(("MAT", "WMMT", "CMMT")):
        d = joint_loo[valid, j] - ref_three[valid, j]
        print(f"joint LOO {name:5s} bias {np.nanmean(d):+.4f} RMSE {np.sqrt(np.nanmean(d * d)):.4f}")
    print("joint LOO parameter mean", joint_params.mean(axis=0), "sd", joint_params.std(axis=0))

    print("valid", int(valid.sum()), "of", len(valid))
    for name, value in pred.items():
        bias, rmse, n = metrics(value, target, valid)
        print(f"{name:25s} bias {bias:+.4f} RMSE {rmse:.4f} n={n}")
    print("fixed gamma", gamma_fixed)
    print("fixed gamma + offset", coefs["fixed_gamma_plus_offset"],
          "equiv gamma", -coefs["fixed_gamma_plus_offset"][1])
    print("ERA scale + offset", coefs["era_scale_plus_offset"])

    # Leave-one-out validation for the two fitted global strategies.
    for model in ("fixed_gamma_plus_offset", "ERA40_scale_plus_offset"):
        holdout = np.full(len(target), np.nan)
        for i in np.where(valid)[0]:
            train = valid.copy(); train[i] = False
            if model == "fixed_gamma_plus_offset":
                x = np.column_stack([np.ones(train.sum()), dh[train]])
                c = np.linalg.lstsq(x, target[train] - base_era_month[train], rcond=None)[0]
                holdout[i] = base_era_month[i] + c[0] + c[1] * dh[i]
            else:
                x = np.column_stack([np.ones(train.sum()), era_effect[train]])
                c = np.linalg.lstsq(x, target[train] - base_era_month[train], rcond=None)[0]
                holdout[i] = base_era_month[i] + c[0] + c[1] * era_effect[i]
        bias, rmse, n = metrics(holdout, target, valid)
        print(f"LOO {model:21s} bias {bias:+.4f} RMSE {rmse:.4f} n={n}")

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", newline="", encoding="utf-8-sig") as fp:
        fields = ["row", "s25_name", "site_elev", "grid_elev", "delta_h_km",
                  "mat_s25", "mat_era40", "mat_fixed_gamma",
                  "mat_fixed_gamma_plus_offset", "mat_era40_scale_plus_offset",
                  "mat_joint", "wmmt_joint", "cmmt_joint",
                  "valid"]
        writer = csv.DictWriter(fp, fieldnames=fields)
        writer.writeheader()
        for i, r in enumerate(rows):
            writer.writerow({
                "row": i + 1,
                "s25_name": r["s25_name"],
                "site_elev": hs[i],
                "grid_elev": hgrid[i],
                "delta_h_km": dh[i],
                "mat_s25": target[i],
                "mat_era40": pred["ERA40_monthly"][i],
                "mat_fixed_gamma": pred["fixed_gamma"][i],
                "mat_fixed_gamma_plus_offset": pred["fixed_gamma_plus_offset"][i],
                "mat_era40_scale_plus_offset": pred["ERA40_scale_plus_offset"][i],
                "mat_joint": pred_three[i, 0],
                "wmmt_joint": pred_three[i, 1],
                "cmmt_joint": pred_three[i, 2],
                "valid": int(valid[i]),
            })
    print("saved", OUT)


if __name__ == "__main__":
    main()
