# -*- coding: utf-8 -*-
"""Predict the complete S25/CLAMP climate table from coordinates.

The input contains sample coordinates and, when available, the sample
elevation.  The executable samples the 12 monthly WorldClim 2.0 rasters,
the WorldClim elevation raster, and the monthly ERA-40 lapse-rate field.  It
then applies the calibrated S25 temperature correction and calculates the
eleven annual CLAMP variables.

The raster files are deliberately kept outside the executable because the
WorldClim archives are large.  Use ``--data-root`` to point to the directory
containing those archives.
"""

from __future__ import print_function

import argparse
import csv
import math
import os
import re
import sys
import zipfile
from pathlib import Path

# A one-file PyInstaller build extracts its payload under ``_MEIPASS``.  The
# GDAL library emits a harmless warning when its small schema directory is not
# discoverable, so point it at the bundled schema when present.
if getattr(sys, "frozen", False) and getattr(sys, "_MEIPASS", None):
    _bundled_gdal_data = Path(sys._MEIPASS) / "rasterio" / "gdal_data"
    if _bundled_gdal_data.exists():
        os.environ.setdefault("GDAL_DATA", str(_bundled_gdal_data))

import numpy as np
import rasterio
from rasterio.windows import Window


VERSION = "2.0.0"
MONTHS = ["%02d" % i for i in range(1, 13)]
RES = 1.0 / 120.0
LON0 = -180.0
LAT0 = 90.0

# Latest fitted S25 temperature calibration.  Gamma is in K/km and delta_h is
# in km.  These are the coefficients used by the verified S25 replay.
OFFSET_C = 0.07709488
ERA_SCALE = 0.03535485
GAMMA_OFFSET = 1.41001133

CLIMATE_VARIABLES = [
    "MAT", "WMMT", "CMMT", "GROWSEAS", "GSP", "MMGSP",
    "Three_WET", "Three_DRY", "RH", "SH", "ENTHAL",
]


class InputError(ValueError):
    pass


def _number(value, field, row_number, allow_blank=False):
    if value is None or str(value).strip() == "":
        if allow_blank:
            return None
        raise InputError("第 %d 行的 %s 为空" % (row_number, field))
    try:
        result = float(str(value).strip())
    except ValueError:
        raise InputError("第 %d 行的 %s 不是数字: %r" %
                         (row_number, field, value))
    if not math.isfinite(result):
        raise InputError("第 %d 行的 %s 不是有限数值" % (row_number, field))
    return result


def _field(row, names):
    for name in names:
        if name in row:
            return row[name]
    return None


def _fmt(value, digits=8):
    if value is None:
        return ""
    try:
        value = float(value)
    except (TypeError, ValueError):
        return ""
    if not math.isfinite(value):
        return ""
    return ("%%.%df" % digits) % value


def _fmt_int(value):
    if value is None:
        return ""
    try:
        value = float(value)
    except (TypeError, ValueError):
        return ""
    return "" if not math.isfinite(value) else str(int(round(value)))


def _natural_month_key(name):
    match = re.search(r"(?:_|-)(0?[1-9]|1[0-2])(?:_|\.)", name)
    return int(match.group(1)) if match else 99


def _find_month_members(zip_path, variable):
    with zipfile.ZipFile(str(zip_path)) as archive:
        names = [name for name in archive.namelist()
                 if name.lower().endswith((".tif", ".tiff"))]
    names = sorted(names, key=_natural_month_key)
    if len(names) != 12:
        raise InputError("%s 中应有 12 个 GeoTIFF，实际为 %d 个" %
                         (zip_path.name, len(names)))
    return names


def _find_single_member(zip_path):
    with zipfile.ZipFile(str(zip_path)) as archive:
        names = [name for name in archive.namelist()
                 if name.lower().endswith((".tif", ".tiff"))]
    if len(names) != 1:
        raise InputError("%s 中应有 1 个高程 GeoTIFF，实际为 %d 个" %
                         (zip_path.name, len(names)))
    return names[0]


def _vsizip(zip_path, member):
    # GDAL accepts forward slashes after /vsizip/ on Windows and Linux.
    return "/vsizip/" + str(zip_path).replace("\\", "/") + "/" + member


def _locate_data_root(requested):
    candidates = []
    if requested:
        candidates.append(Path(requested))
    candidates.extend([
        Path(r"D:\worldclim2"),
        Path.cwd() / "worldclim2",
        Path(sys.executable).resolve().parent / "worldclim2",
        Path(sys.executable).resolve().parent,
    ])
    for candidate in candidates:
        if (candidate / "era40_fields.npz").exists():
            return candidate
    shown = ", ".join(str(p) for p in candidates)
    raise InputError("找不到数据目录。已检查: %s。请使用 --data-root 指定。" % shown)


def _load_input_rows(path):
    with Path(path).open("r", newline="", encoding="utf-8-sig") as fp:
        reader = csv.DictReader(fp)
        if reader.fieldnames is None:
            raise InputError("输入 CSV 没有表头")
        rows = list(reader)
    if not rows:
        raise InputError("输入 CSV 没有数据行")

    parsed = []
    for row_number, row in enumerate(rows, 2):
        sample = str(_field(row, ("sample", "name", "Sample")) or
                     "row_%d" % (row_number - 1)).strip()
        lat = _number(_field(row, ("lat", "latitude", "Latitude")),
                      "lat", row_number)
        lon = _number(_field(row, ("lon", "longitude", "Longitude")),
                      "lon", row_number)
        if not -90.0 <= lat <= 90.0:
            raise InputError("第 %d 行的纬度超出 -90 到 90: %s" %
                             (row_number, lat))
        if not -180.0 <= lon <= 180.0:
            raise InputError("第 %d 行的经度超出 -180 到 180: %s" %
                             (row_number, lon))
        site_elev = _number(
            _field(row, ("site_elev_m", "elev_m", "elevation_m", "elev")),
            "site_elev_m", row_number, allow_blank=True)
        grid_elev = _number(_field(row, ("grid_elev_m", "grid_elev")),
                            "grid_elev_m", row_number, allow_blank=True)
        parsed.append({
            "sample": sample,
            "lat": lat,
            "lon": lon,
            "site_elev_m": site_elev,
            "grid_elev_m": grid_elev,
        })
    return parsed


def _fractional_pixels(lat, lon, width, height):
    # WorldClim global rasters have cell centres at -179.995 ... 179.995 and
    # 89.995 ... -89.995.  Wrapping the longitude keeps the bilinear sample
    # continuous across the dateline.
    lon = ((np.asarray(lon, float) + 180.0) % 360.0) - 180.0
    lat = np.asarray(lat, float)
    col = (lon - LON0) / RES - 0.5
    row = (LAT0 - lat) / RES - 0.5
    i0 = np.floor(col).astype(np.int64)
    j0 = np.floor(row).astype(np.int64)
    i0 = np.clip(i0, 0, width - 2)
    j0 = np.clip(j0, 0, height - 2)
    u = np.clip(col - i0, 0.0, 1.0)
    v = np.clip(row - j0, 0.0, 1.0)
    return j0, i0, u, v


def _sample_raster(path, lat, lon, invalid_cutoff):
    """Bilinearly sample a global WorldClim raster without loading it all."""
    lat = np.asarray(lat, float)
    lon = np.asarray(lon, float)
    result = np.full(lat.shape, np.nan, dtype=float)
    with rasterio.Env(GDAL_CACHEMAX=256):
        with rasterio.open(path) as src:
            j0, i0, u, v = _fractional_pixels(lat, lon, src.width, src.height)
            # WorldClim files are stored as one full-width strip per row.
            # Reading moderate row chunks avoids a full 1.7 GB raster while
            # preventing one decompression per point.
            chunk_rows = 256
            for r0 in range(0, src.height, chunk_rows):
                r1_exclusive = min(r0 + chunk_rows, src.height - 1)
                selected = np.where((j0 >= r0) & (j0 < r1_exclusive))[0]
                if selected.size == 0:
                    continue
                count = r1_exclusive + 1 - r0
                strip = src.read(1, window=Window(0, r0, src.width, count),
                                 boundless=False).astype(float, copy=False)
                jj = j0[selected] - r0
                ii = i0[selected]
                a00 = strip[jj, ii]
                a01 = strip[jj, ii + 1]
                a10 = strip[jj + 1, ii]
                a11 = strip[jj + 1, ii + 1]
                valid = ((a00 > invalid_cutoff) & (a01 > invalid_cutoff) &
                         (a10 > invalid_cutoff) & (a11 > invalid_cutoff) &
                         np.isfinite(a00) & np.isfinite(a01) &
                         np.isfinite(a10) & np.isfinite(a11))
                values = ((1.0 - u[selected]) * (1.0 - v[selected]) * a00 +
                          u[selected] * (1.0 - v[selected]) * a01 +
                          (1.0 - u[selected]) * v[selected] * a10 +
                          u[selected] * v[selected] * a11)
                result[selected[valid]] = values[valid]
                del strip
    return result


def _bilinear_era(arr, lat, lon, longitude_mode):
    """Sample one ERA-40 field.  The source longitude axis is 0..357.5."""
    lat = np.asarray(lat, float)
    lon = np.asarray(lon, float)
    glat = 90.0 - 2.5 * np.arange(arr.shape[0])
    glon = 2.5 * np.arange(arr.shape[1])
    order = np.argsort(glat)
    la = glat[order]
    if longitude_mode == "wrap360":
        lo = lon % 360.0
    else:
        # Legacy mode is kept for bitwise-compatible replay of the fitted S25
        # coefficients.  The old table extrapolated negative longitudes from
        # the first 0-degree ERA-40 cells.
        lo = lon
    j = np.clip(np.searchsorted(la, lat) - 1, 0, len(la) - 2)
    i = np.clip(np.searchsorted(glon, lo) - 1, 0, len(glon) - 2)
    v = (lat - la[j]) / (la[j + 1] - la[j])
    u = (lo - glon[i]) / (glon[i + 1] - glon[i])
    field = np.asarray(arr)[order]
    return ((1.0 - u) * (1.0 - v) * field[j, i] +
            u * (1.0 - v) * field[j, i + 1] +
            (1.0 - u) * v * field[j + 1, i] +
            u * v * field[j + 1, i + 1])


def _lapse_class(site_elev, high_threshold, very_high_threshold):
    if site_elev >= very_high_threshold:
        return "very_high"
    if site_elev >= high_threshold:
        return "high"
    return "core"


def _three_month_sums(prec):
    return (prec + np.roll(prec, -1, axis=1) +
            np.roll(prec, -2, axis=1)) / 10.0


def _calculate(tgrid, prec, vapr, gamma, site_elev, grid_elev,
               classes, strategy):
    n = len(site_elev)
    dh = (site_elev - grid_elev) / 1000.0
    empirical_lapse = ERA_SCALE * gamma + GAMMA_OFFSET
    selected_lapse = empirical_lapse.copy()
    corrected = tgrid + OFFSET_C - empirical_lapse * dh[:, None]
    rate_source = np.full(n, "s25_empirical", dtype=object)
    if strategy == "high-altitude-safe":
        high = np.array([c != "core" for c in classes])
        corrected[high] = tgrid[high] - gamma[high] * dh[high, None]
        selected_lapse[high] = gamma[high]
        rate_source[high] = "local_era40_gamma"

    temp_ok = np.all(np.isfinite(corrected), axis=1)
    prec_ok = np.all(np.isfinite(prec), axis=1)
    vapr_ok = np.all(np.isfinite(vapr), axis=1)
    grid_ok = np.isfinite(grid_elev)

    values = {name: np.full(n, np.nan, dtype=float)
              for name in CLIMATE_VARIABLES}
    values["MAT"][temp_ok] = np.mean(corrected[temp_ok], axis=1)
    values["WMMT"][temp_ok] = np.max(corrected[temp_ok], axis=1)
    values["CMMT"][temp_ok] = np.min(corrected[temp_ok], axis=1)
    values["GROWSEAS"][temp_ok] = np.sum(
        corrected[temp_ok] >= 10.0, axis=1).astype(float)

    temp_prec_ok = temp_ok & prec_ok
    gsp = np.full(n, np.nan, dtype=float)
    gsp[temp_prec_ok] = np.where(
        corrected[temp_prec_ok] >= 10.0, prec[temp_prec_ok], 0.0).sum(axis=1) / 10.0
    values["GSP"] = gsp
    values["MMGSP"] = gsp / np.maximum(values["GROWSEAS"], 1.0)
    values["MMGSP"][~temp_prec_ok] = np.nan
    q3 = _three_month_sums(prec)
    values["Three_WET"][prec_ok] = np.max(q3[prec_ok], axis=1)
    values["Three_DRY"][prec_ok] = np.min(q3[prec_ok], axis=1)

    temp_vapr_ok = temp_ok & vapr_ok
    es = 6.112 * np.exp(17.67 * corrected / (corrected + 243.5))
    ev = np.minimum(10.0 * vapr, es)
    rh = np.full(n, np.nan, dtype=float)
    sh = np.full(n, np.nan, dtype=float)
    enthal = np.full(n, np.nan, dtype=float)
    pressure = 1013.25 * np.maximum(1.0 - 2.25577e-5 * site_elev, 1e-6) ** 5.25588
    mixing = 622.0 * ev / (pressure[:, None] - 0.378 * ev)
    rh[temp_vapr_ok] = np.mean(100.0 * ev[temp_vapr_ok] /
                               np.maximum(es[temp_vapr_ok], 1e-6), axis=1)
    sh[temp_vapr_ok] = np.mean(mixing[temp_vapr_ok], axis=1)
    values["RH"] = rh
    values["SH"] = sh
    values["ENTHAL"] = (274.72806 + 1.000483 * values["MAT"] +
                         3.674194 * values["SH"] +
                         0.00348357 * values["MAT"] * values["SH"]) / 10.0
    values["ENTHAL"][~(temp_vapr_ok & grid_ok)] = np.nan
    values["MAT"][~(temp_ok & grid_ok)] = np.nan
    values["WMMT"][~(temp_ok & grid_ok)] = np.nan
    values["CMMT"][~(temp_ok & grid_ok)] = np.nan
    values["GROWSEAS"][~(temp_ok & grid_ok)] = np.nan
    values["GSP"][~(temp_prec_ok & grid_ok)] = np.nan
    values["MMGSP"][~(temp_prec_ok & grid_ok)] = np.nan
    values["Three_WET"][~(prec_ok & grid_ok)] = np.nan
    values["Three_DRY"][~(prec_ok & grid_ok)] = np.nan
    values["RH"][~(temp_vapr_ok & grid_ok)] = np.nan
    values["SH"][~(temp_vapr_ok & grid_ok)] = np.nan
    status = []
    for i in range(n):
        reasons = []
        if not grid_ok[i]:
            reasons.append("grid_elev_nodata")
        if not temp_ok[i]:
            reasons.append("tavg_nodata")
        if not prec_ok[i]:
            reasons.append("prec_nodata")
        if not vapr_ok[i]:
            reasons.append("vapr_nodata")
        status.append("ok" if not reasons else ";".join(reasons))
    return values, dh, empirical_lapse, selected_lapse, rate_source, status


def _build_output(rows, lat, lon, site_elev, grid_elev, classes, values,
                  dh, empirical_lapse, selected_lapse, gamma, corrected,
                  rate_source, status, include_monthly):
    out = []
    for i, row in enumerate(rows):
        item = {
            "sample": row["sample"],
            "lat": _fmt(lat[i], 6),
            "lon": _fmt(lon[i], 6),
            "site_elev_m": _fmt(site_elev[i], 3),
            "grid_elev_m": _fmt(grid_elev[i], 3),
            "delta_h_m": _fmt(dh[i] * 1000.0, 3),
            "lapse_class": classes[i],
            "rate_source": rate_source[i],
            "s25_lapse_mean_k_per_km": _fmt(np.nanmean(empirical_lapse[i])),
            "selected_lapse_mean_k_per_km": _fmt(np.nanmean(selected_lapse[i])),
            "local_era40_lapse_mean_k_per_km": _fmt(np.nanmean(gamma[i])),
            "status": status[i],
        }
        for name in CLIMATE_VARIABLES:
            out_value = values[name][i]
            item[name] = _fmt_int(out_value) if name == "GROWSEAS" else _fmt(out_value)
        if include_monthly:
            for month_index, month in enumerate(MONTHS):
                item["tgrid_%s" % month] = _fmt(row.get("_tgrid", np.full(12, np.nan))[month_index])
                item["prec_%s" % month] = _fmt(row.get("_prec", np.full(12, np.nan))[month_index])
                item["vapr_%s" % month] = _fmt(row.get("_vapr", np.full(12, np.nan))[month_index])
                item["gamma_%s" % month] = _fmt(gamma[i, month_index])
                item["lapse_%s" % month] = _fmt(selected_lapse[i, month_index])
                item["t_site_%s" % month] = _fmt(corrected[i, month_index])
        out.append(item)
    return out


def _write_output(path, output_rows, include_monthly):
    fields = [
        "sample", "lat", "lon", "site_elev_m", "grid_elev_m", "delta_h_m",
        "lapse_class", "rate_source", "s25_lapse_mean_k_per_km",
        "selected_lapse_mean_k_per_km", "local_era40_lapse_mean_k_per_km",
    ] + CLIMATE_VARIABLES + ["status"]
    if include_monthly:
        for prefix in ("tgrid", "prec", "vapr", "gamma", "lapse", "t_site"):
            fields.extend("%s_%s" % (prefix, month) for month in MONTHS)
    with Path(path).open("w", newline="", encoding="utf-8-sig") as fp:
        writer = csv.DictWriter(fp, fieldnames=fields)
        writer.writeheader()
        writer.writerows(output_rows)


def _describe():
    print("S25 complete climate predictor %s" % VERSION)
    print("")
    print("Input: sample, lat, lon, site_elev_m")
    print("Data sampled: WorldClim 2.0 tavg/prec/vapr, WorldClim elevation, ERA-40 Gamma")
    print("")
    print("S25 empirical temperature correction")
    print("  L_S25(m) = %.8f * Gamma_ERA40(m) + %.8f K/km" %
          (ERA_SCALE, GAMMA_OFFSET))
    print("  T_site(m) = T_grid(m) + %.8f - L_S25(m) * delta_h_km" % OFFSET_C)
    print("")
    print("Altitude quality-control boundaries")
    print("  core       < 2000 m, dense part of the current S25 calibration")
    print("  high       2000-3000 m, sparse extrapolation zone")
    print("  very_high  >= 3000 m, only a few S25 stations")
    print("  latest uses the continuous S25 formula and flags the class")
    print("  high-altitude-safe uses local ERA-40 Gamma for high and very_high")
    print("")
    print("Output variables: %s" % ", ".join(CLIMATE_VARIABLES))
    print("The boundaries are QA boundaries from the S25 elevation distribution,")
    print("not newly fitted physical breakpoints. Change them with the CLI if needed.")


def run(args):
    rows = _load_input_rows(args.input)
    data_root = _locate_data_root(args.data_root)
    required = ["tavg_30s.zip", "prec_30s.zip", "vapr_30s.zip",
                "era40_fields.npz"]
    missing = [name for name in required if not (data_root / name).exists()]
    if missing:
        raise InputError("数据目录缺少: %s" % ", ".join(missing))
    elev_tif = data_root / "wc21_elev.tif"
    elev_zip = data_root / "wc21_elev_30s.zip"
    if not elev_tif.exists() and not elev_zip.exists():
        raise InputError("数据目录缺少 wc21_elev.tif 或 wc21_elev_30s.zip")

    lat = np.array([row["lat"] for row in rows], dtype=float)
    lon = np.array([row["lon"] for row in rows], dtype=float)
    grid_elev_sample = np.array([
        np.nan if row["grid_elev_m"] is None else row["grid_elev_m"]
        for row in rows
    ], dtype=float)
    site_elev_input = np.array([
        np.nan if row["site_elev_m"] is None else row["site_elev_m"]
        for row in rows
    ], dtype=float)

    if elev_tif.exists():
        elev_path = str(elev_tif)
    else:
        elev_path = _vsizip(elev_zip, _find_single_member(elev_zip))
    raster_grid_elev = _sample_raster(elev_path, lat, lon, -1000.0)
    grid_elev = np.where(np.isfinite(grid_elev_sample), grid_elev_sample,
                         raster_grid_elev)
    # A missing site elevation means the user requested a coordinate-only
    # sample.  In that case the grid elevation is the transparent default and
    # delta_h is zero.
    site_elev = np.where(np.isfinite(site_elev_input), site_elev_input, grid_elev)

    monthly = {}
    for variable, cutoff in (("tavg", -1000.0), ("prec", -1000.0),
                             ("vapr", -100.0)):
        archive = data_root / (variable + "_30s.zip")
        members = _find_month_members(archive, variable)
        monthly[variable] = np.column_stack([
            _sample_raster(_vsizip(archive, member), lat, lon, cutoff)
            for member in members
        ])

    era = np.load(str(data_root / "era40_fields.npz"), allow_pickle=False)
    gamma = np.column_stack([
        _bilinear_era(era["gamma"][month], lat, lon, args.era_longitude_mode)
        for month in range(12)
    ])
    classes = [_lapse_class(float(site_elev[i]), args.high_altitude_threshold,
                            args.very_high_altitude_threshold)
               if np.isfinite(site_elev[i]) else "invalid"
               for i in range(len(rows))]
    values, dh, empirical_lapse, selected_lapse, rate_source, status = _calculate(
        monthly["tavg"], monthly["prec"], monthly["vapr"], gamma,
        site_elev, grid_elev, classes, args.strategy)
    corrected = monthly["tavg"] + OFFSET_C - selected_lapse * dh[:, None]
    if args.strategy == "high-altitude-safe":
        high = np.array([c != "core" for c in classes])
        corrected[high] = monthly["tavg"][high] - gamma[high] * dh[high, None]
    for i, row in enumerate(rows):
        row["_tgrid"] = monthly["tavg"][i]
        row["_prec"] = monthly["prec"][i]
        row["_vapr"] = monthly["vapr"][i]
    output_rows = _build_output(
        rows, lat, lon, site_elev, grid_elev, classes, values, dh,
        empirical_lapse, selected_lapse, gamma, corrected, rate_source, status,
        args.include_monthly)
    Path(args.output).parent.mkdir(parents=True, exist_ok=True)
    _write_output(args.output, output_rows, args.include_monthly)

    counts = {}
    for row in output_rows:
        counts[row["lapse_class"]] = counts.get(row["lapse_class"], 0) + 1
    ok = sum(row["status"] == "ok" for row in output_rows)
    print("已处理 %d 行，完整有效 %d 行" % (len(output_rows), ok))
    print("海拔分类: %s" % ", ".join("%s=%d" % item
                                     for item in sorted(counts.items())))
    print("策略: %s，ERA-40 经度模式: %s" %
          (args.strategy, args.era_longitude_mode))
    print("数据目录: %s" % data_root)
    print("输出: %s" % Path(args.output).resolve())


def build_parser():
    parser = argparse.ArgumentParser(
        description="从坐标和海拔直接预测完整 S25/CLAMP 11 项气候变量")
    parser.add_argument("--input", help="输入 CSV，至少包含 lat, lon")
    parser.add_argument("--output", help="输出 CSV")
    parser.add_argument("--data-root", help="WorldClim/ERA-40 数据目录，默认 D:\\worldclim2")
    parser.add_argument("--strategy", choices=("latest", "high-altitude-safe"),
                        default="latest",
                        help="latest 使用连续 S25 经验式，high-altitude-safe 对高海拔使用本地 ERA-40 Gamma")
    parser.add_argument("--high-altitude-threshold", type=float, default=2000.0,
                        help="高海拔质量控制线，默认 2000 m")
    parser.add_argument("--very-high-altitude-threshold", type=float, default=3000.0,
                        help="极高海拔质量控制线，默认 3000 m")
    parser.add_argument("--era-longitude-mode", choices=("legacy", "wrap360"),
                        default="legacy",
                        help="legacy 用于严格复现旧 S25 标定，wrap360 用于 ERA-40 0-360 经度的物理环绕采样")
    parser.add_argument("--include-monthly", action="store_true",
                        help="把12个月的栅格值、递减率和站点温度也写入输出")
    parser.add_argument("--describe", action="store_true", help="打印公式和海拔分层依据")
    parser.add_argument("--version", action="version", version=VERSION)
    return parser


def main(argv=None):
    args = build_parser().parse_args(argv)
    if args.describe:
        _describe()
        return 0
    if not args.input or not args.output:
        build_parser().error("运行计算时必须同时提供 --input 和 --output，或使用 --describe")
    if args.very_high_altitude_threshold <= args.high_altitude_threshold:
        build_parser().error("very-high 阈值必须大于 high-altitude 阈值")
    try:
        run(args)
    except (OSError, ValueError, rasterio.errors.RasterioError, zipfile.BadZipFile) as exc:
        print("错误: %s" % exc, file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())

