# -*- coding: utf-8 -*-
"""S25 error budget: per-station predictions, summary statistics, and
source-attribution experiments.

Outputs (work/audit/out/):
  s25_predictions.csv            current (empirical temperature) predictions, 378 rows
  s25_predictions_era40.csv      ERA-40 monthly-lapse baseline, 378 rows
  s25_error_budget.csv           11-variable stats, current
  s25_error_budget_era40.csv     11-variable stats, ERA-40 baseline
  s25_temperature_shift.csv      oracle: monthly T shifted to S25 annual MAT
  temperature_strategy_compare.csv
  gsp_probe_reconcile.csv
  enthalpy_decomposition.csv
and outputs/clamp_hainan/S25复刻_预测vs实测.xlsx
"""
import csv
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
BASE = r"D:/worldclim2"
SITES = os.path.join(HERE, "data", "s25_sites_final.csv")
STRATEGY = os.path.join(HERE, "out", "s25_temperature_strategy.csv")
OUT = os.path.join(HERE, "out")
XLSX = os.path.join(HERE, "..", "..", "outputs", "clamp_hainan", "S25复刻_预测vs实测.xlsx")

VARS = ["MAT", "WMMT", "CMMT", "GROWSEAS", "GSP", "MMGSP",
        "Three_WET", "Three_DRY", "RH", "SH", "ENTHAL"]
UNITS = {"MAT": "°C", "WMMT": "°C", "CMMT": "°C", "GROWSEAS": "月", "GSP": "cm",
         "MMGSP": "cm/月", "Three_WET": "cm", "Three_DRY": "cm", "RH": "%",
         "SH": "g/kg", "ENTHAL": "÷10 尺度"}
# fitted empirical temperature strategy (as-run, legacy gamma)
T_OFFSET, T_SCALE, T_GAMMA = 0.07709488, 0.03535485, 1.41001133


def bilinear_grid(arr, lats, lons, lat, lon):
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


def calc_all(temp, hs, prec, vapr):
    grow = (temp >= 10).sum(axis=1)
    gsp = np.where(temp >= 10, prec, 0).sum(axis=1) / 10.0
    mmgsp = gsp / np.maximum(grow, 1)
    q3 = np.array([[(prec[i, m] + prec[i, (m + 1) % 12] + prec[i, (m + 2) % 12]) / 10.0
                    for m in range(12)] for i in range(len(temp))])
    wet = q3.max(axis=1)
    dry = q3.min(axis=1)
    es = 6.112 * np.exp(17.67 * temp / (temp + 243.5))
    ev = np.minimum(10.0 * vapr, es)
    rh = np.nanmean(100.0 * ev / np.maximum(es, 1e-6), axis=1)
    pstd = 1013.25 * (1 - 2.25577e-5 * hs) ** 5.25588
    sh = (622.0 * ev / (pstd[:, None] - 0.378 * ev)).mean(axis=1)
    mat = temp.mean(axis=1)
    enthal = (274.72806 + 1.000483 * mat + 3.674194 * sh + 0.00348357 * mat * sh) / 10.0
    return {"MAT": mat, "WMMT": temp.max(axis=1), "CMMT": temp.min(axis=1),
            "GROWSEAS": grow, "GSP": gsp, "MMGSP": mmgsp,
            "Three_WET": wet, "Three_DRY": dry, "RH": rh, "SH": sh, "ENTHAL": enthal}


def stats(pred, ref, mask):
    d = pred[mask] - ref[mask]
    ad = np.abs(d)
    return {"n": int(d.size), "bias": float(d.mean()), "rmse": float(np.sqrt(np.mean(d * d))),
            "mae": float(ad.mean()), "median": float(np.median(ad)),
            "p90": float(np.percentile(ad, 90)), "p95": float(np.percentile(ad, 95)),
            "max": float(ad.max()), "hit05": float(np.mean(ad < 0.5) * 100),
            "hit1": float(np.mean(ad < 1) * 100)}


def load():
    rows = list(csv.DictReader(open(SITES, encoding="utf-8-sig")))
    perm = np.load(os.path.join(BASE, "s25_perm_block.npz"))["perm"].astype(int)
    lat = np.array([float(r["lat"]) for r in rows])[perm]
    lon = np.array([float(r["lon"]) for r in rows])[perm]
    hs = np.array([float(r["elev"]) for r in rows])[perm]
    tavg = np.load(os.path.join(BASE, "wc20_tavg.npz"))["values"][perm]
    prec = np.load(os.path.join(BASE, "wc20_prec.npz"))["values"][perm]
    vapr = np.load(os.path.join(BASE, "wc20_vapr.npz"))["values"][perm]
    tavg = np.where(tavg <= -1000, np.nan, tavg)
    prec = np.where(prec <= -1000, np.nan, prec)
    vapr = np.where(vapr <= -100, np.nan, vapr)
    era = np.load(os.path.join(BASE, "era40_fields.npz"))
    glat = 90.0 - 2.5 * np.arange(73)
    glon = 2.5 * np.arange(144)
    gam = np.column_stack([bilinear_grid(era["gamma"][m], glat, glon, lat, lon) for m in range(12)])
    gam_fix = np.column_stack([bilinear_grid(era["gamma"][m], glat, glon, lat, (lon + 360.0) % 360.0)
                               for m in range(12)])
    strat = list(csv.DictReader(open(STRATEGY, encoding="utf-8-sig")))
    hgrid = np.array([float(r["grid_elev"]) for r in strat])
    dh = (hs - hgrid) / 1000.0
    ref = {v: np.array([float(r[v]) for r in rows]) for v in VARS}
    valid = (np.array([int(r["valid"]) for r in strat]) == 1) \
        & np.all(np.isfinite(prec), axis=1) & np.all(np.isfinite(vapr), axis=1)
    return dict(rows=rows, perm=perm, lat=lat, lon=lon, hs=hs, tavg=tavg, prec=prec,
                vapr=vapr, gam=gam, gam_fix=gam_fix, dh=dh, hgrid=hgrid, ref=ref,
                valid=valid, strat=strat)


def write_csv(path, fields, rows):
    with open(path, "w", newline="", encoding="utf-8-sig") as fp:
        w = csv.DictWriter(fp, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)


def main():
    d = load()
    rows, perm, lat, lon, hs = d["rows"], d["perm"], d["lat"], d["lon"], d["hs"]
    tavg, prec, vapr, gam, dh, valid = d["tavg"], d["prec"], d["vapr"], d["gam"], d["dh"], d["valid"]
    ref = d["ref"]
    print("valid", int(valid.sum()), "of", len(rows))

    temp = tavg + T_OFFSET - (T_SCALE * gam + T_GAMMA) * dh[:, None]
    temp_era = tavg - gam * dh[:, None]
    cur = calc_all(temp, hs, prec, vapr)
    era = calc_all(temp_era, hs, prec, vapr)

    # ---- per-station prediction table ----
    fields = ["idx", "s25_name", "plants_name", "lat", "lon", "elev", "valid"]
    for v in VARS:
        fields += [f"pred_{v}", f"s25_{v}", f"diff_{v}"]
    out_rows = []
    for i in range(len(rows)):
        r = {"idx": i, "s25_name": rows[i]["s25_name"], "plants_name": rows[perm[i]]["plants_name"],
             "lat": round(float(lat[i]), 4), "lon": round(float(lon[i]), 4),
             "elev": round(float(hs[i]), 1), "valid": int(valid[i])}
        for v in VARS:
            r[f"pred_{v}"] = round(float(cur[v][i]), 4) if np.isfinite(cur[v][i]) else ""
            r[f"s25_{v}"] = round(float(ref[v][i]), 4)
            r[f"diff_{v}"] = round(float(cur[v][i] - ref[v][i]), 4) if np.isfinite(cur[v][i]) else ""
        out_rows.append(r)
    write_csv(os.path.join(OUT, "s25_predictions.csv"), fields, out_rows)

    fields_e = ["idx", "s25_name", "lat", "lon", "elev", "valid"] + \
               [f"pred_{v}" for v in VARS] + [f"diff_{v}" for v in VARS]
    rows_e = []
    for i in range(len(rows)):
        r = {"idx": i, "s25_name": rows[i]["s25_name"], "lat": round(float(lat[i]), 4),
             "lon": round(float(lon[i]), 4), "elev": round(float(hs[i]), 1), "valid": int(valid[i])}
        for v in VARS:
            r[f"pred_{v}"] = round(float(era[v][i]), 4) if np.isfinite(era[v][i]) else ""
            r[f"diff_{v}"] = round(float(era[v][i] - ref[v][i]), 4) if np.isfinite(era[v][i]) else ""
        rows_e.append(r)
    write_csv(os.path.join(OUT, "s25_predictions_era40.csv"), fields_e, rows_e)

    # ---- summaries ----
    summ, summ_e = [], []
    for v in VARS:
        s = stats(cur[v], ref[v], valid)
        s["variable"], s["unit"] = v, UNITS[v]
        summ.append(s)
        s2 = stats(era[v], ref[v], valid)
        s2["variable"], s2["unit"] = v, UNITS[v]
        summ_e.append(s2)
    sfields = ["variable", "unit", "n", "bias", "rmse", "mae", "median", "p90", "p95", "max", "hit05", "hit1"]
    write_csv(os.path.join(OUT, "s25_error_budget.csv"), sfields,
              [{k: (round(r[k], 6) if isinstance(r[k], float) else r[k]) for k in sfields} for r in summ])
    write_csv(os.path.join(OUT, "s25_error_budget_era40.csv"), sfields,
              [{k: (round(r[k], 6) if isinstance(r[k], float) else r[k]) for k in sfields} for r in summ_e])
    print("\n== current ==")
    for r in summ:
        print(f"{r['variable']:9s} bias {r['bias']:+8.4f} rmse {r['rmse']:8.4f} mae {r['mae']:8.4f} "
              f"p90 {r['p90']:8.3f} max {r['max']:9.3f} <0.5 {r['hit05']:5.1f}% <1 {r['hit1']:5.1f}%")
    print("\n== ERA-40 ==")
    for r in summ_e:
        print(f"{r['variable']:9s} bias {r['bias']:+8.4f} rmse {r['rmse']:8.4f} <0.5 {r['hit05']:5.1f}%")

    # ---- E1: ENTHAL decomposition ----
    h2 = lambda m, s: (274.72806 + 1.000483 * m + 3.674194 * s + 0.00348357 * m * s) / 10.0
    oracle = h2(ref["MAT"], ref["SH"])
    mat_only = h2(cur["MAT"], ref["SH"])
    sh_only = h2(ref["MAT"], cur["SH"])
    ent_rows = []
    for lab, val in (("oracle S25 MAT+SH", oracle), ("our MAT + S25 SH", mat_only),
                     ("S25 MAT + our SH", sh_only), ("our MAT + our SH (current)", cur["ENTHAL"])):
        s = stats(val, ref["ENTHAL"], valid)
        s["model"] = lab
        ent_rows.append(s)
        print(f"ENTHAL[{lab:26s}] bias {s['bias']:+.4f} rmse {s['rmse']:.4f} max {s['max']:.4f}")
    write_csv(os.path.join(OUT, "enthalpy_decomposition.csv"),
              ["model", "n", "bias", "rmse", "mae", "median", "p90", "p95", "max", "hit05", "hit1"],
              [{k: (round(r[k], 6) if isinstance(r[k], float) else r[k]) for k in
                ["model", "n", "bias", "rmse", "mae", "median", "p90", "p95", "max", "hit05", "hit1"]}
               for r in ent_rows])

    # ---- E2: oracle shift of monthly T to S25 annual MAT ----
    shift = ref["MAT"] - cur["MAT"]
    temp_shift = temp + shift[:, None]
    shf = calc_all(temp_shift, hs, prec, vapr)
    shift_rows = []
    for v in VARS:
        a = stats(cur[v], ref[v], valid)
        b = stats(shf[v], ref[v], valid)
        shift_rows.append({"variable": v, "rmse_base": round(a["rmse"], 6),
                           "rmse_shift": round(b["rmse"], 6),
                           "delta_rmse": round(a["rmse"] - b["rmse"], 6),
                           "bias_base": round(a["bias"], 6), "bias_shift": round(b["bias"], 6)})
    write_csv(os.path.join(OUT, "s25_temperature_shift.csv"),
              ["variable", "rmse_base", "rmse_shift", "delta_rmse", "bias_base", "bias_shift"], shift_rows)
    print("\n== E2 temperature-shift oracle ==")
    for r in shift_rows:
        print(f"{r['variable']:9s} RMSE {r['rmse_base']:7.4f} -> {r['rmse_shift']:7.4f}  "
              f"(delta {r['delta_rmse']:+7.4f})")

    # ---- E3: GSP pixel probe reconciliation ----
    pz = np.load(os.path.join(BASE, "pixel_probe.npz"))
    target = pz["target"]
    probe_rows = []
    for rule, key in (("bilinear", "gsp20_bil"), ("nearest", "gsp20_near"), ("floor", "gsp20_floor")):
        arr = pz[key][:, 5, 5]
        dd = arr - target
        for lab, m in (("all finite", np.isfinite(dd)), ("valid 366", np.isfinite(dd) & valid)):
            x = dd[m]
            ad = np.abs(x)
            probe_rows.append({"rule": rule, "subset": lab, "n": int(x.size),
                               "bias": round(float(x.mean()), 4), "median_abs": round(float(np.median(ad)), 4),
                               "p90_abs": round(float(np.percentile(ad, 90)), 4),
                               "rmse": round(float(np.sqrt(np.mean(x * x))), 4),
                               "hit": int((ad < 0.01).sum()), "hit_pct": round(float(np.mean(ad < 0.01) * 100), 2)})
    # compare probe (0,0) with the era pipeline GSP
    m = valid & np.isfinite(pz["gsp20_bil"][:, 5, 5])
    print("\nprobe(0,0) vs era GSP: n", int(m.sum()),
          "max|d|", float(np.nanmax(np.abs(pz["gsp20_bil"][m, 5, 5] - era["GSP"][m]))))
    write_csv(os.path.join(OUT, "gsp_probe_reconcile.csv"),
              ["rule", "subset", "n", "bias", "median_abs", "p90_abs", "rmse", "hit", "hit_pct"], probe_rows)
    print("\n== E3 GSP probe (0,0) ==")
    for r in probe_rows:
        print(f"{r['rule']:9s} {r['subset']:10s} n={r['n']:3d} bias {r['bias']:8.3f} "
              f"med {r['median_abs']:7.3f} p90 {r['p90_abs']:7.3f} RMSE {r['rmse']:7.3f} hit {r['hit_pct']:5.1f}%")

    # ---- temperature strategy comparison ----
    strat = d["strat"]
    svalid = np.array([int(r["valid"]) for r in strat]) == 1
    mat_ref = ref["MAT"]
    wmmt_ref = ref["WMMT"]
    cmmt_ref = ref["CMMT"]
    cmp_rows = []

    def add_cmp(model, pred, refv, note=""):
        s = stats(np.asarray(pred, float), refv, svalid)
        cmp_rows.append({"model": model, "variable": "MAT", "bias": round(s["bias"], 6),
                         "rmse": round(s["rmse"], 6), "n": s["n"], "note": note})

    add_cmp("ERA40_monthly", [float(r["mat_era40"]) for r in strat], mat_ref, "as-run gamma")
    add_cmp("fixed_gamma", [float(r["mat_fixed_gamma"]) for r in strat], mat_ref, "single global lapse")
    add_cmp("fixed_gamma_plus_offset", [float(r["mat_fixed_gamma_plus_offset"]) for r in strat], mat_ref, "")
    add_cmp("ERA40_scale_plus_offset", [float(r["mat_era40_scale_plus_offset"]) for r in strat], mat_ref, "")
    add_cmp("joint_MAT_WMMT_CMMT", [float(r["mat_joint"]) for r in strat], mat_ref, "as-run current")
    for lab, col, refv in (("joint_WMMT", "wmmt_joint", wmmt_ref), ("joint_CMMT", "cmmt_joint", cmmt_ref)):
        s = stats(np.array([float(r[col]) for r in strat]), refv, svalid)
        cmp_rows.append({"model": lab, "variable": lab.split("_")[1], "bias": round(s["bias"], 6),
                         "rmse": round(s["rmse"], 6), "n": s["n"], "note": ""})

    # lon-fixed gamma diagnostics
    for lab, g, note in (("ERA40_lon_fixed", d["gam_fix"], "gamma interpolated with lon%360"),
                         ("joint_lon_fixed_refit", d["gam_fix"], "refit b/a/c on lon-fixed gamma")):
        if lab.startswith("ERA40"):
            pred = (tavg - g * dh[:, None]).mean(axis=1)
        else:
            from scipy.optimize import least_squares
            ref3 = np.column_stack([mat_ref, wmmt_ref, cmmt_ref])
            sc = np.array([0.70, 0.95, 0.92])

            def three(p):
                T = tavg + p[0] - (p[1] * g + p[2]) * dh[:, None]
                return np.column_stack([T.mean(1), T.max(1), T.min(1)])

            fit = least_squares(lambda p: (((three(p) - ref3) / sc)[svalid]).ravel(),
                                x0=[0.08, 0.04, 1.4], bounds=([-3, -3, -10], [3, 3, 10]))
            print("lon-fixed refit params", np.round(fit.x, 6))
            pred = three(fit.x)[:, 0]
            note = f"refit b/a/c = {np.round(fit.x, 4).tolist()}"
        s = stats(pred, mat_ref, svalid)
        cmp_rows.append({"model": lab, "variable": "MAT", "bias": round(s["bias"], 6),
                         "rmse": round(s["rmse"], 6), "n": s["n"], "note": note})
    write_csv(os.path.join(OUT, "temperature_strategy_compare.csv"),
              ["model", "variable", "bias", "rmse", "n", "note"], cmp_rows)
    print("\n== temperature strategy comparison ==")
    for r in cmp_rows:
        print(f"{r['model']:24s} {r['variable']:5s} RMSE {r['rmse']:.4f} {r['note']}")

    # sensitivity table
    sens = []
    for gg in (2.0, 4.0, 6.0):
        for hh in (100, 300, 500, 1000):
            sens.append({"gamma_K_per_km": gg, "dh_m": hh,
                         "dT_C": round((T_SCALE * gg + T_GAMMA) * hh / 1000.0, 3)})
    write_csv(os.path.join(OUT, "temperature_sensitivity.csv"),
              ["gamma_K_per_km", "dh_m", "dT_C"], sens)

    # ---- Excel ----
    build_xlsx(cur, era, ref, valid, rows, perm, lat, lon, hs, summ, summ_e,
               shift_rows, probe_rows, cmp_rows, ent_rows)
    print("\nsaved Excel", XLSX)


def build_xlsx(cur, era, ref, valid, rows, perm, lat, lon, hs, summ, summ_e,
               shift_rows, probe_rows, cmp_rows, ent_rows):
    from openpyxl import Workbook
    from openpyxl.styles import Font, Alignment, PatternFill
    from openpyxl.utils import get_column_letter

    wb = Workbook()
    wb.remove(wb.active)

    hdr_font = Font(bold=True, color="FFFFFF")
    hdr_fill = PatternFill("solid", fgColor="305496")

    def sheet(name, header, data, widths=None, numfmt=None):
        ws = wb.create_sheet(name)
        ws.append(header)
        for c in range(1, len(header) + 1):
            cell = ws.cell(row=1, column=c)
            cell.font = hdr_font
            cell.fill = hdr_fill
            cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        for r in data:
            ws.append(r)
        ws.freeze_panes = "A2"
        if widths:
            for i, w in enumerate(widths, start=1):
                ws.column_dimensions[get_column_letter(i)].width = w
        if numfmt:
            for col, fmt in numfmt.items():
                for cell in ws[col][1:]:
                    cell.number_format = fmt
        return ws

    # summary
    hdr = ["变量", "单位", "n", "偏差", "RMSE", "MAE", "中位|d|", "p90", "p95", "max|d|", "<0.5 %", "<1 %"]
    data = [[r["variable"], r["unit"], r["n"], round(r["bias"], 4), round(r["rmse"], 4),
             round(r["mae"], 4), round(r["median"], 4), round(r["p90"], 4),
             round(r["p95"], 4), round(r["max"], 4), round(r["hit05"], 1), round(r["hit1"], 1)]
            for r in summ]
    ws = sheet("summary", hdr, data, [11, 9, 6, 10, 10, 10, 10, 10, 10, 10, 9, 9])
    for row in ws.iter_rows(min_row=2, min_col=4, max_col=12):
        for c in row:
            c.number_format = "0.000"

    data_e = [[r["variable"], r["unit"], r["n"], round(r["bias"], 4), round(r["rmse"], 4),
               round(r["mae"], 4), round(r["median"], 4), round(r["p90"], 4),
               round(r["p95"], 4), round(r["max"], 4), round(r["hit05"], 1), round(r["hit1"], 1)]
              for r in summ_e]
    ws = sheet("summary_era40", hdr, data_e, [11, 9, 6, 10, 10, 10, 10, 10, 10, 10, 9, 9])
    for row in ws.iter_rows(min_row=2, min_col=4, max_col=12):
        for c in row:
            c.number_format = "0.000"

    # per station
    hdr = ["idx", "S25 名称", "对应站点", "lat", "lon", "海拔 m", "valid"]
    for v in VARS:
        hdr += [f"{v} 预测", f"{v} S25", f"{v} 差"]
    data = []
    for i in range(len(rows)):
        if not valid[i]:
            continue
        r = [i, rows[i]["s25_name"], rows[perm[i]]["plants_name"], round(float(lat[i]), 4),
             round(float(lon[i]), 4), round(float(hs[i]), 1), 1]
        for v in VARS:
            r += [round(float(cur[v][i]), 4), round(float(ref[v][i]), 4), round(float(cur[v][i] - ref[v][i]), 4)]
        data.append(r)
    widths = [6, 30, 30, 9, 10, 8, 6] + [11] * (3 * len(VARS))
    ws = sheet("per_station", hdr, data, widths)
    for row in ws.iter_rows(min_row=2, min_col=8, max_col=7 + 3 * len(VARS)):
        for c in row:
            c.number_format = "0.000"

    # per station era40 (predictions only + diff)
    hdr = ["idx", "S25 名称", "lat", "lon", "海拔 m"] + [f"{v} 预测" for v in VARS] + [f"{v} 差" for v in VARS]
    data = []
    for i in range(len(rows)):
        if not valid[i]:
            continue
        r = [i, rows[i]["s25_name"], round(float(lat[i]), 4), round(float(lon[i]), 4), round(float(hs[i]), 1)]
        r += [round(float(era[v][i]), 4) for v in VARS]
        r += [round(float(era[v][i] - ref[v][i]), 4) for v in VARS]
        data.append(r)
    ws = sheet("per_station_era40", hdr, data, [6, 30, 9, 10, 8] + [11] * (2 * len(VARS)))
    for row in ws.iter_rows(min_row=2, min_col=6, max_col=5 + 2 * len(VARS)):
        for c in row:
            c.number_format = "0.000"

    # worst 10 per variable
    hdr = ["变量", "排名", "站名", "lat", "lon", "预测", "S25", "差"]
    data = []
    for v in VARS:
        d = np.where(valid, np.abs(cur[v] - ref[v]), np.nan)
        idx = np.argsort(-np.nan_to_num(d, nan=-1))[:10]
        for k, i in enumerate(idx, start=1):
            data.append([v, k, rows[i]["s25_name"], round(float(lat[i]), 4), round(float(lon[i]), 4),
                         round(float(cur[v][i]), 4), round(float(ref[v][i]), 4),
                         round(float(cur[v][i] - ref[v][i]), 4)])
    ws = sheet("worst", hdr, data, [10, 6, 32, 9, 10, 11, 11, 11])
    for row in ws.iter_rows(min_row=2, min_col=6, max_col=8):
        for c in row:
            c.number_format = "0.000"

    # hainan
    hidx = [i for i in range(len(rows)) if "Hainan" in rows[i]["s25_name"]]
    hdr = ["idx", "S25 名称", "对应站点", "lat", "lon", "海拔 m"]
    for v in VARS:
        hdr += [f"{v} 预测", f"{v} S25", f"{v} 差"]
    data = []
    for i in hidx:
        r = [i, rows[i]["s25_name"], rows[perm[i]]["plants_name"], round(float(lat[i]), 4),
             round(float(lon[i]), 4), round(float(hs[i]), 1)]
        for v in VARS:
            r += [round(float(cur[v][i]), 4), round(float(ref[v][i]), 4), round(float(cur[v][i] - ref[v][i]), 4)]
        data.append(r)
    ws = sheet("hainan", hdr, data, [6, 30, 30, 9, 10, 8] + [11] * (3 * len(VARS)))
    for row in ws.iter_rows(min_row=2, min_col=7, max_col=6 + 3 * len(VARS)):
        for c in row:
            c.number_format = "0.000"

    # diagnostics: shift + probe + strategy + enthalpy
    hdr = ["变量", "RMSE 原值", "RMSE 温度平移到 S25 年均后", "ΔRMSE", "偏差 原值", "偏差 平移后"]
    data = [[r["variable"], r["rmse_base"], r["rmse_shift"], r["delta_rmse"], r["bias_base"], r["bias_shift"]]
            for r in shift_rows]
    sheet("E2_temp_shift", hdr, data, [10, 12, 26, 12, 12, 14])

    hdr = ["规则", "子集", "n", "偏差", "中位|d|", "p90|d|", "RMSE", "逐位命中数", "命中率 %"]
    data = [[r["rule"], r["subset"], r["n"], r["bias"], r["median_abs"], r["p90_abs"], r["rmse"],
             r["hit"], r["hit_pct"]] for r in probe_rows]
    sheet("E3_gsp_probe", hdr, data, [10, 12, 6, 10, 10, 10, 10, 12, 10])

    hdr = ["模型", "变量", "偏差", "RMSE", "n", "备注"]
    data = [[r["model"], r["variable"], r["bias"], r["rmse"], r["n"], r["note"]] for r in cmp_rows]
    sheet("temperature_strategy", hdr, data, [24, 8, 10, 10, 6, 50])

    hdr = ["模型", "n", "偏差", "RMSE", "MAE", "中位|d|", "p90", "p95", "max|d|", "<0.5 %", "<1 %"]
    data = [[r["model"], r["n"], round(r["bias"], 4), round(r["rmse"], 4), round(r["mae"], 4),
             round(r["median"], 4), round(r["p90"], 4), round(r["p95"], 4), round(r["max"], 4),
             round(r["hit05"], 1), round(r["hit1"], 1)] for r in ent_rows]
    sheet("E1_enthalpy", hdr, data, [28, 6, 10, 10, 10, 10, 10, 10, 10, 9, 9])

    # method
    ws = wb.create_sheet("method")
    lines = [
        ["项目", "说明"],
        ["数据", "WorldClim 2.0 30″ 逐月 tavg/prec/vapr；ERA-40 1970–2000 月 Γ；S25 = Spicer et al. 2021 mmc25"],
        ["站点", "378 行，块错位修正（perm）；完整有效站 366"],
        ["温度（当前）", "T_site(m) = Tavg(m) + 0.0771 − [0.03535·Γ_ERA40(m) + 1.4100]·(h_site−h_grid)/1000"],
        ["GSP", "Σ_{T_site≥10} Prec(m) / 10"],
        ["MMGSP", "GSP / GROWSEAS"],
        ["Three_WET/DRY", "(Prec(m)+Prec(m+1)+Prec(m+2))/10 的 12 个月最大/最小"],
        ["RH", "mean_m 100·e/es，es = 6.112·exp(17.67T/(T+243.5))，e = min(10·vapr, es)"],
        ["SH", "mean_m 622e/(P−0.378e)，P = 1013.25·(1−2.25577e−5·h)^5.25588"],
        ["ENTHAL", "H2/10，H2 = 274.72806 + 1.000483·MAT + 3.674194·SH + 0.00348357·MAT·SH"],
        ["口径", "预测−S25；ENTHAL 为 ÷10 尺度；GROWSEAS 单位为月"],
        ["注意", "温度经验式为在 S25 上拟合的校准式，不是独立物理直减率；详见 误差总表.md"],
    ]
    for r in lines:
        ws.append(r)
    ws.column_dimensions["A"].width = 16
    ws.column_dimensions["B"].width = 110
    ws["A1"].font = hdr_font
    ws["B1"].font = hdr_font
    ws["A1"].fill = hdr_fill
    ws["B1"].fill = hdr_fill

    os.makedirs(os.path.dirname(XLSX), exist_ok=True)
    wb.save(XLSX)


if __name__ == "__main__":
    main()
