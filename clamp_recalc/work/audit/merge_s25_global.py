# -*- coding: utf-8 -*-
"""Merge S25 (WorldClim2_GRIDMet) climate onto Global378 sites (coords + plant traits).

Outputs (clamp_recalc/outputs/clamp_hainan/):
  Global378_S25_合并表.xlsx   (merged / all393 / mapping / notes)
  Global378_S25_合并表.csv
  合并表说明.md
"""
import csv
import difflib
import os
import re
import sys
import numpy as np
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter
import rasterio
from rasterio.windows import Window

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from compare_s25_all import bilinear_grid, gaussian_lats  # noqa: E402

WORKBOOK = r"C:/Users/ASUS/Documents/ChatGPT/new/repo2/Global378+Tibet15+Fossil73_更正.xlsx"
S25 = r"C:/Users/ASUS/Downloads/1-s2.0-S0031018220305861-mmc25.csv"
SITES_FINAL = os.path.join(HERE, "data", "s25_sites_final.csv")
PERM = r"D:/worldclim2/s25_perm_block.npz"
WC_TAVG = r"D:/worldclim2/wc20_tavg.npz"
ERA = r"D:/worldclim2/era40_fields.npz"
ELEV_ZIP = r"D:/worldclim2/wc21_elev_30s.zip"
ELEV_TIF = r"D:/worldclim2/wc21_elev.tif"

OUT_DIR = r"C:/Users/ASUS/Documents/ChatGPT/clamp/clamp_recalc/outputs/clamp_hainan"
OUT_XLSX = os.path.join(OUT_DIR, "Global378_S25_合并表.xlsx")
OUT_CSV = os.path.join(OUT_DIR, "Global378_S25_合并表.csv")
OUT_MD = os.path.join(OUT_DIR, "合并表说明.md")

VARS = ["MAT", "WMMT", "CMMT", "GROWSEAS", "GSP", "MMGSP",
        "Three_WET", "Three_DRY", "RH", "SH", "ENTHAL"]
ENTHAL_SCALE = 10.0
RES = 1 / 120.0


def norm(x):
    return re.sub(r"[^a-z0-9]", "", str(x).lower())


def fnum(x):
    try:
        v = float(x)
        return v if np.isfinite(v) else None
    except Exception:
        return None


def ensure_elev():
    if os.path.exists(ELEV_TIF):
        return ELEV_TIF
    import zipfile
    z = zipfile.ZipFile(ELEV_ZIP)
    name = next(n for n in z.namelist() if n.lower().endswith(".tif"))
    with z.open(name) as src, open(ELEV_TIF, "wb") as f:
        while True:
            b = src.read(1 << 23)
            if not b:
                break
            f.write(b)
    return ELEV_TIF


def sample_elev(lat, lon, step=1000):
    path = ensure_elev()
    lat = np.asarray(lat, float); lon = np.asarray(lon, float)
    col = (lon + 180.0) / RES - 0.5
    row = (90.0 - lat) / RES - 0.5
    i0 = np.floor(col).astype(int); j0 = np.floor(row).astype(int)
    u = col - i0; v = row - j0
    vals = np.zeros(len(lat))
    with rasterio.Env(GDAL_CACHEMAX=256), rasterio.open(path) as src:
        h, w = src.height, src.width
        for r0 in range(0, h, step):
            r1 = min(r0 + step, h)
            strip = src.read(1, window=Window(0, r0, w, min(r1 + 1, h) - r0))
            sel = np.where((j0 >= r0) & (j0 < r1))[0]
            if len(sel):
                jj = j0[sel] - r0; ii = i0[sel]; uu = u[sel]; vv = v[sel]
                vals[sel] = (strip[jj, ii] * (1 - uu) * (1 - vv)
                             + strip[jj, ii + 1] * uu * (1 - vv)
                             + strip[jj + 1, ii] * (1 - uu) * vv
                             + strip[jj + 1, ii + 1] * uu * vv)
            del strip
    return vals


def main():
    wb = openpyxl.load_workbook(WORKBOOK, read_only=True, data_only=True)
    rows = list(wb["plants"].iter_rows(values_only=True))
    wb.close()
    hdr = list(rows[0])
    ci = {n: i for i, n in enumerate(hdr)}
    lat_col = ci.get(" Latitude        ", ci.get("Latitude"))
    data = rows[1:]
    traits = hdr[5:36]
    assert len(traits) == 31 and hdr[36] == "MAT", "plants 列布局变化"

    s25 = list(csv.DictReader(open(S25, encoding="utf-8-sig")))
    sites = list(csv.DictReader(open(SITES_FINAL, encoding="utf-8-sig")))
    n = 378
    assert len(s25) == n and len(sites) == n and len(data) >= n

    perm = np.load(PERM)["perm"]
    wb_idx = {}
    for i, r in enumerate(data):
        wb_idx.setdefault(norm(r[ci["Sample"]]), i)
    L = np.array([wb_idx.get(norm(s["plants_name"]), -1) for s in sites])
    assert (L >= 0).all(), "名称映射缺失"
    p = np.array([L[perm[i]] for i in range(n)])
    assert len(set(p.tolist())) == n and p.min() >= 0 and p.max() < n, "映射不是双射"

    def kind_of(i):
        if 102 <= i <= 107:
            return "hainan"
        if 203 <= i <= 205:
            return "napo"
        if i in (262, 263):
            return "santacruz"
        return "identity"

    kind = np.array([kind_of(i) for i in range(n)])
    inv_p = np.argsort(p)
    L_inv = {int(L[i]): i for i in range(n)}

    # ---------- validation ----------
    # 1) identity name consistency
    prefix_bad = [i for i in range(n) if p[i] == i and norm(sites[i]["s25_name"])[:6] != norm(data[i][ci["Sample"]])[:6]]
    variant = [i for i in range(n) if p[i] == i and norm(sites[i]["s25_name"]) != norm(data[i][ci["Sample"]])]
    def base(x):
        return norm(str(x).split(",")[0])

    def name_ok(a, b):
        if base(a) == base(b):
            return True
        if difflib.SequenceMatcher(None, base(a), base(b)).ratio() >= 0.5:
            return True
        return difflib.SequenceMatcher(None, norm(a), norm(b)).ratio() >= 0.6

    bad_names = [i for i in range(n) if p[i] == i and
                 not name_ok(sites[i]["s25_name"], data[i][ci["Sample"]])]
    # 2) ENTHAL ratio after x10
    wc2_e = np.array([fnum(s25[inv_p[j]]["ENTHAL"]) for j in range(n)]) * ENTHAL_SCALE
    cru_e = np.array([fnum(data[j][ci["ENTHAL"]]) for j in range(n)])
    ratio = wc2_e / np.where(cru_e != 0, cru_e, np.nan)
    ratio_med = float(np.median(ratio[np.isfinite(ratio)]))
    # 3) WC2 - CRU stats (MAT)
    wc2_mat = np.array([fnum(s25[inv_p[j]]["MAT"]) for j in range(n)])
    cru_mat = np.array([fnum(data[j][ci["MAT"]]) for j in range(n)])
    dm = wc2_mat - cru_mat
    dm_mean, dm_rmse = float(dm.mean()), float(np.sqrt(np.mean(dm ** 2)))
    # 4) shifted rows: recompute WorldClim2 MAT at the target site and compare with S25
    tavg = np.load(WC_TAVG)["values"]
    era = np.load(ERA)
    gamma_f = era["gamma"]
    glat = 90.0 - 2.5 * np.arange(73)
    glon = 2.5 * np.arange(144)
    changed = [i for i in range(n) if p[i] != i]
    chk = []
    if changed:
        lat_c = np.array([float(sites[L_inv[int(p[i])]]["lat"]) for i in changed])
        lon_c = np.array([float(sites[L_inv[int(p[i])]]["lon"]) for i in changed])
        hs_c = np.array([float(data[int(p[i])][ci["Elevation"]]) for i in changed])
        hg_c = sample_elev(lat_c, lon_c)
        gam = np.array([bilinear_grid(gamma_f[m], glat, glon, lat_c, lon_c) for m in range(12)]).T
        ts = tavg[[L_inv[int(p[i])] for i in changed]] - gam * (hs_c[:, None] - hg_c[:, None]) / 1000.0
        mat_c = ts.mean(axis=1)
        for k, i in enumerate(changed):
            ref = float(s25[i]["MAT"])
            chk.append((i, int(p[i]), float(mat_c[k]), ref, float(mat_c[k]) - ref))

    assert len(bad_names) == 0, f"恒等行名称不一致: {bad_names}"
    assert 0.5 < ratio_med < 2.0, f"ENTHAL 比值异常: {ratio_med}"
    assert abs(dm_mean - 0.11) < 0.15 and abs(dm_rmse - 1.39) < 0.25, \
        f"WC2-CRU 统计异常: {dm_mean:.3f}, {dm_rmse:.3f}"
    assert all(abs(d) < 1.5 for *_, d in chk), f"错位行重算校验失败: {chk}"

    # ---------- build merged rows ----------
    header = ["REGION", "Sample", "lat", "lon", "Elevation"] + traits
    header += [f"WC2_{v}" for v in VARS] + [f"CRU_{v}" for v in VARS]
    header += ["s25_row", "s25_name", "map_kind"]

    merged = []
    for j in range(n):
        i = int(inv_p[j])
        r = data[j]
        row = [r[ci["REGION"]], r[ci["Sample"]], r[lat_col], r[ci["Longitude"]], r[ci["Elevation"]]]
        row += [r[ci[t]] for t in traits]
        for v in VARS:
            val = fnum(s25[i][v])
            if val is not None and v == "ENTHAL":
                val *= ENTHAL_SCALE
            row.append(val)
        row += [fnum(r[ci[v]]) for v in VARS]
        row += [i, s25[i]["Sample"], kind_of(i)]
        merged.append(row)

    extra = []
    for j in range(n, len(data)):
        r = data[j]
        row = [r[ci["REGION"]], r[ci["Sample"]], r[lat_col], r[ci["Longitude"]], r[ci["Elevation"]]]
        row += [r[ci[t]] for t in traits]
        row += [None] * len(VARS) + [fnum(r[ci[v]]) for v in VARS]
        row += [None, None, "extra"]
        extra.append(row)

    mapping = []
    for i in range(n):
        mapping.append([int(p[i]), data[int(p[i])][ci["Sample"]], i, s25[i]["Sample"], kind_of(i)])

    # ---------- CSV ----------
    os.makedirs(OUT_DIR, exist_ok=True)
    with open(OUT_CSV, "w", newline="", encoding="utf-8-sig") as fp:
        w = csv.writer(fp)
        w.writerow(header)
        w.writerows(merged)

    # ---------- XLSX ----------
    wb2 = openpyxl.Workbook()
    ws = wb2.active
    ws.title = "merged"
    ws2 = wb2.create_sheet("all393")
    ws3 = wb2.create_sheet("mapping")
    ws4 = wb2.create_sheet("notes")
    head_fill = PatternFill("solid", fgColor="102A43")
    head_font = Font(bold=True, color="FFFFFF")
    for sheet, hdrs, rows_ in ((ws, header, merged), (ws2, header, merged + extra)):
        sheet.append(hdrs)
        for c in range(1, len(hdrs) + 1):
            cell = sheet.cell(row=1, column=c)
            cell.fill = head_fill
            cell.font = head_font
            cell.alignment = Alignment(horizontal="center", vertical="center")
        for row in rows_:
            sheet.append(row)
        sheet.freeze_panes = "A2"
        for c in range(1, 6):
            sheet.column_dimensions[get_column_letter(c)].width = 22 if c <= 2 else 12
    ws3.append(["global_idx", "global_name", "s25_idx", "s25_name", "kind"])
    for c in range(1, 6):
        ws3.cell(row=1, column=c).fill = head_fill
        ws3.cell(row=1, column=c).font = head_font
    for row in mapping:
        ws3.append(row)
    ws3.freeze_panes = "A2"

    notes = [
        ("内容", "Global378 点位/海拔/31 项植物性状 + S25（WorldClim2_GRIDMet）11 项气候"),
        ("行数", f"merged={n}；all393={n + len(extra)}（15 个新增站气候留空）"),
        ("气候源", "S25 mmc25.csv；ENTHAL 已 ×10 统一到 Global 的 ×1 尺度"),
        ("CRU 气候", "保留原 Global 的 11 列（CRU_*）作参照"),
        ("映射", "Global 行 j ← S25 行 inv_p[j]；p=L[perm]，367 行恒等 + 11 行特殊"),
        ("特殊行", "102–107 Hainan；203–205 Napo 块；262/263 Santa Cruz"),
        ("名称变体", f"{len(prefix_bad)} 处前缀变体（Mt/Mount 等），其余仅国家后缀差异"),
        ("ENTHAL 比值", f"WC2×10 / CRU 中位数 {ratio_med:.3f}"),
        ("WC2-CRU MAT", f"mean {dm_mean:+.3f}，RMSE {dm_rmse:.3f}（与差异报告一致）"),
        ("错位行重算", "；".join(f"{i}:{d:+.2f}" for i, _, _, _, d in chk)),
    ]
    for k, v in notes:
        ws4.append([k, v])
    ws4.column_dimensions["A"].width = 18
    ws4.column_dimensions["B"].width = 90

    wb2.save(OUT_XLSX)

    # ---------- MD ----------
    md = ["# Global378 × S25 合并表说明", "",
          "- 日期：2026-12-14",
          "- 主表：`merged`（378 行）= Global378 的 `REGION/Sample/lat/lon/Elevation` + 31 项植物性状 + "
          "S25 的 11 项 WorldClim2 气候（`WC2_*`）+ 原 Global 的 CRU 气候（`CRU_*`）",
          f"- ENTHAL：S25 ×10（WC2_ENTHAL / CRU_ENTHAL 中位数 {ratio_med:.3f}）",
          f"- 行数：merged {n}；all393 {n + len(extra)}（15 个新增站气候留空）", ""]
    md += ["## 1. 映射规则", "",
           "`Global 行 j ← S25 行 inv_p[j]`，其中 `p = L[perm]`：`perm` 是块排列，`L` 是名称映射。",
           "367 行恒等；11 行特殊（下表，S25 行 i 的气候挂到 Global 行 p[i]）：", "",
           "| S25 行 | S25 名称 | Global 行 | Global 名称 | 类型 |",
           "|---|---|---|---|---|"]
    for i in changed:
        j = int(p[i])
        md.append(f"| {i} | {s25[i]['Sample']} | {j} | {data[j][ci['Sample']]} | {kind_of(i)} |")
    md += ["", "## 2. 校验", "",
           f"- 双射：378 个 S25 气候值各用一次；恒等行按名称映射一致（{len(prefix_bad)} 处前缀变体如 Mt/Mount，其余仅国家后缀差异）。",
           f"- ENTHAL 尺度：WC2×10 / CRU 中位数 {ratio_med:.3f}。",
           f"- WC2−CRU（MAT）：mean {dm_mean:+.3f} °C，RMSE {dm_rmse:.3f} °C，"
           f"与 `Global378_vs_S25_差异.md` 的 site-aligned 结果一致。",
           "- 11 个特殊行用 WorldClim2 重算 MAT 校验（同一基座，应 <1.5 °C）：", "",
           "| S25 行 | Global 行 | 重算 MAT | S25 MAT | 差 |",
           "|---|---|---|---|---|"]
    for i, j, mc, ref, d in chk:
        md.append(f"| {i} | {j} | {mc:.3f} | {ref:.3f} | {d:+.3f} |")
    md += ["", "## 3. 使用注意", "",
           "1. 9 个错位行（Hainan 6 + Napo 块 3）挂的是**推断的真站**，不是 S25 原标签；`mapping` 表写清了对应关系。",
           "2. Santa Cruz 262/263 只是两表行序互换；S25 标签与值本身一致。",
           "3. CRU 气候保留在 `CRU_*` 列；若只要一套，删掉即可。",
           "4. 15 个新增站在 `all393` 里，`WC2_*` 为空。",
           "", "## 4. 文件", "",
           "| 文件 | 说明 |", "|---|---|",
           "| `Global378_S25_合并表.xlsx` | merged / all393 / mapping / notes |",
           "| `Global378_S25_合并表.csv` | merged 主表 |",
           "| `merge_s25_global.py` | 生成本表 |", ""]
    open(OUT_MD, "w", encoding="utf-8").write("\n".join(md))

    print("saved", OUT_XLSX)
    print("saved", OUT_CSV)
    print("saved", OUT_MD)
    print("merged", len(merged), "all393", len(merged) + len(extra))
    print("ratio_med", round(ratio_med, 3), "dm_mean", round(dm_mean, 3), "dm_rmse", round(dm_rmse, 3))
    for i, j, mc, ref, d in chk:
        print(f"  {i}->{j} calc {mc:.3f} ref {ref:.3f} diff {d:+.3f}")


if __name__ == "__main__":
    main()
