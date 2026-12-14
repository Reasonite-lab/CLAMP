# -*- coding: utf-8 -*-
"""Portable S25 temperature lapse-rate calculator.

This entry point deliberately uses only the Python standard library so that it
can be distributed as a small Windows executable.  The input CSV contains the
already extracted WorldClim monthly temperatures and ERA-40 monthly lapse
rates.  It applies the latest S25 empirical calibration and writes corrected
monthly temperatures plus the diagnostic lapse-rate fields.

The method is

    L_S25(m) = 0.03535485 * Gamma_ERA40(m) + 1.41001133  [K/km]
    T_site(m) = T_grid(m) + 0.07709488 - L_S25(m) * dh_km

where dh_km = (site_elev_m - grid_elev_m) / 1000.
"""

from __future__ import print_function

import argparse
import csv
import math
import sys
from pathlib import Path


VERSION = "1.0.0"
OFFSET_C = 0.07709488
ERA_SCALE = 0.03535485
GAMMA_OFFSET = 1.41001133
DEFAULT_GAMMA = 4.5
MONTHS = ["%02d" % i for i in range(1, 13)]
TGRID_FIELDS = ["tgrid_%s" % m for m in MONTHS]
GAMMA_FIELDS = ["gamma_%s" % m for m in MONTHS]


def _number(value, field, row_number):
    if value is None or str(value).strip() == "":
        raise ValueError("第 %d 行的 %s 为空" % (row_number, field))
    try:
        number = float(str(value).strip())
    except ValueError:
        raise ValueError("第 %d 行的 %s 不是数字: %r" % (row_number, field, value))
    if not math.isfinite(number):
        raise ValueError("第 %d 行的 %s 不是有限数值" % (row_number, field))
    return number


def _optional_number(value, field, row_number):
    if value is None or str(value).strip() == "":
        return None
    return _number(value, field, row_number)


def lapse_class(site_elev_m, high_threshold, very_high_threshold):
    if site_elev_m >= very_high_threshold:
        return "very_high"
    if site_elev_m >= high_threshold:
        return "high"
    return "core"


def _fmt(value):
    return "%.8f" % value


def describe():
    print("S25 temperature lapse calculator %s" % VERSION)
    print("")
    print("Latest empirical formula")
    print("  L_S25(m) = %.8f * Gamma_ERA40(m) + %.8f K/km" %
          (ERA_SCALE, GAMMA_OFFSET))
    print("  T_site(m) = T_grid(m) + %.8f - L_S25(m) * (site_elev-grid_elev)/1000" %
          OFFSET_C)
    print("")
    print("Altitude classes used for diagnostics")
    print("  core       < 2000 m, inside the dense part of the S25 calibration")
    print("  high       2000-3000 m, sparse extrapolation zone")
    print("  very_high  >= 3000 m, only six S25 stations and manual review advised")
    print("")
    print("The class boundaries are QA boundaries derived from the current S25")
    print("elevation distribution. They are not newly fitted physical breakpoints.")
    print("Use --strategy high-altitude-safe to use local ERA-40 Gamma directly")
    print("for high and very_high rows. The default latest strategy uses the")
    print("continuous empirical formula for every row and flags extrapolation.")


def transform_row(row, row_number, args):
    sample = str(row.get("sample", "")).strip() or "row_%d" % row_number
    site_elev = _number(row.get("site_elev_m"), "site_elev_m", row_number)
    grid_elev = _number(row.get("grid_elev_m"), "grid_elev_m", row_number)
    dh_m = site_elev - grid_elev
    dh_km = dh_m / 1000.0
    klass = lapse_class(site_elev, args.high_altitude_threshold,
                        args.very_high_altitude_threshold)

    tgrid = []
    gamma = []
    gamma_default_used = False
    for month, tfield, gfield in zip(MONTHS, TGRID_FIELDS, GAMMA_FIELDS):
        tgrid.append(_number(row.get(tfield), tfield, row_number))
        g = _optional_number(row.get(gfield), gfield, row_number)
        if g is None:
            g = args.gamma_default
            gamma_default_used = True
        gamma.append(g)

    empirical_lapse = [ERA_SCALE * g + GAMMA_OFFSET for g in gamma]
    if args.strategy == "high-altitude-safe" and klass != "core":
        selected_lapse = list(gamma)
        corrected = [t - g * dh_km for t, g in zip(tgrid, gamma)]
        rate_source = "local_era40_gamma"
    else:
        selected_lapse = list(empirical_lapse)
        corrected = [t + OFFSET_C - l * dh_km
                     for t, l in zip(tgrid, empirical_lapse)]
        rate_source = "s25_empirical"

    warning = ""
    if klass == "high":
        warning = "high_altitude_extrapolation"
    elif klass == "very_high":
        warning = "very_high_altitude_manual_review"
    if gamma_default_used:
        warning = (warning + ";" if warning else "") + "gamma_default_used"

    output = {
        "sample": sample,
        "site_elev_m": _fmt(site_elev),
        "grid_elev_m": _fmt(grid_elev),
        "delta_h_m": _fmt(dh_m),
        "lapse_class": klass,
        "rate_source": rate_source,
        "s25_lapse_mean_k_per_km": _fmt(sum(empirical_lapse) / 12.0),
        "selected_lapse_mean_k_per_km": _fmt(sum(selected_lapse) / 12.0),
        "local_era40_lapse_mean_k_per_km": _fmt(sum(gamma) / 12.0),
        "MAT": _fmt(sum(corrected) / 12.0),
        "WMMT": _fmt(max(corrected)),
        "CMMT": _fmt(min(corrected)),
        "GROWSEAS": str(sum(1 for t in corrected if t >= 10.0)),
        "warning": warning,
    }
    for month, g, l, t in zip(MONTHS, gamma, selected_lapse, corrected):
        output["gamma_%s" % month] = _fmt(g)
        output["lapse_%s" % month] = _fmt(l)
        output["corrected_%s" % month] = _fmt(t)
    return output, gamma_default_used


def run(args):
    input_path = Path(args.input)
    output_path = Path(args.output)
    if not input_path.exists():
        raise ValueError("找不到输入文件: %s" % input_path)
    if args.very_high_altitude_threshold <= args.high_altitude_threshold:
        raise ValueError("very-high 阈值必须大于 high-altitude 阈值")

    with input_path.open("r", newline="", encoding="utf-8-sig") as fp:
        reader = csv.DictReader(fp)
        if reader.fieldnames is None:
            raise ValueError("输入 CSV 没有表头")
        fields = set(reader.fieldnames)
        required = set(["site_elev_m", "grid_elev_m"] + TGRID_FIELDS)
        missing = sorted(required - fields)
        if missing:
            raise ValueError("输入 CSV 缺少字段: %s" % ", ".join(missing))
        rows = list(reader)

    if not rows:
        raise ValueError("输入 CSV 没有数据行")

    outputs = []
    default_count = 0
    for row_number, row in enumerate(rows, 2):
        value, default_used = transform_row(row, row_number, args)
        outputs.append(value)
        default_count += int(default_used)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_fields = [
        "sample", "site_elev_m", "grid_elev_m", "delta_h_m", "lapse_class",
        "rate_source", "s25_lapse_mean_k_per_km",
        "selected_lapse_mean_k_per_km", "local_era40_lapse_mean_k_per_km",
    ]
    output_fields += ["gamma_%s" % m for m in MONTHS]
    output_fields += ["lapse_%s" % m for m in MONTHS]
    output_fields += ["corrected_%s" % m for m in MONTHS]
    output_fields += ["MAT", "WMMT", "CMMT", "GROWSEAS", "warning"]

    with output_path.open("w", newline="", encoding="utf-8-sig") as fp:
        writer = csv.DictWriter(fp, fieldnames=output_fields)
        writer.writeheader()
        writer.writerows(outputs)

    classes = {}
    for row in outputs:
        classes[row["lapse_class"]] = classes.get(row["lapse_class"], 0) + 1
    print("已处理 %d 行" % len(outputs))
    print("分类统计: %s" % ", ".join("%s=%d" % item
                                     for item in sorted(classes.items())))
    if default_count:
        print("警告: %d 行使用了默认 ERA-40 递减率 %.3f K/km。建议补齐 gamma_01-gamma_12。" %
              (default_count, args.gamma_default))
    print("输出: %s" % output_path.resolve())


def parser():
    p = argparse.ArgumentParser(
        description="Apply the latest S25 empirical temperature lapse strategy to a CSV.")
    p.add_argument("--input", help="输入 CSV")
    p.add_argument("--output", help="输出 CSV")
    p.add_argument("--strategy", choices=("latest", "high-altitude-safe"),
                   default="latest",
                   help="latest 使用连续 S25 经验式，high-altitude-safe 对 >= 阈值使用本地 ERA-40 Gamma")
    p.add_argument("--high-altitude-threshold", type=float, default=2000.0,
                   help="高海拔提示线，默认 2000 m")
    p.add_argument("--very-high-altitude-threshold", type=float, default=3000.0,
                   help="极高海拔提示线，默认 3000 m")
    p.add_argument("--gamma-default", type=float, default=DEFAULT_GAMMA,
                   help="gamma 列为空时的默认值，默认 4.5 K/km")
    p.add_argument("--describe", action="store_true", help="打印公式和分层依据")
    p.add_argument("--version", action="version", version=VERSION)
    return p


def main(argv=None):
    args = parser().parse_args(argv)
    if args.describe:
        describe()
        return 0
    if not args.input or not args.output:
        parser().error("运行计算时必须同时提供 --input 和 --output，或使用 --describe")
    try:
        run(args)
    except (OSError, ValueError) as exc:
        print("错误: %s" % exc, file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())

