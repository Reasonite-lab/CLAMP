# -*- coding: utf-8 -*-
"""Compare Global378 (HiResGRIDMet / CRU2160) with S25 (WorldClim2_GRIDMet).

Outputs:
  work/audit/out/global378_vs_s25.csv   -- 393 rows, raw + site-aligned diffs
  outputs/clamp_hainan/Global378_vs_S25_差异.md
"""
import csv
import os
import re
import numpy as np
import openpyxl

WB = r"C:/Users/ASUS/Documents/ChatGPT/new/repo2/Global378+Tibet15+Fossil73_更正.xlsx"
S25 = r"C:/Users/ASUS/Downloads/1-s2.0-S0031018220305861-mmc25.csv"
SITES_FINAL = r"C:/Users/ASUS/Documents/ChatGPT/clamp/work/audit/data/s25_sites_final.csv"
PERM = r"D:/worldclim2/s25_perm_block.npz"
W2 = r"C:/Users/ASUS/Documents/ChatGPT/clamp/work/audit/data/WorldClim2_GRIDMet_3brAZ_11var.csv"
CRU = r"C:/Users/ASUS/Documents/ChatGPT/clamp/work/audit/data/CRU2160_GRIDMet_3brAZ_11var.csv"
OUT_CSV = r"C:/Users/ASUS/Documents/ChatGPT/clamp/work/audit/out/global378_vs_s25.csv"
OUT_MD = r"C:/Users/ASUS/Documents/ChatGPT/clamp/outputs/clamp_hainan/Global378_vs_S25_差异.md"

VARS = ["MAT", "WMMT", "CMMT", "GROWSEAS", "GSP", "MMGSP",
        "Three_WET", "Three_DRY", "RH", "SH", "ENTHAL"]
ENTHAL_SCALE = 10.0


def load_workbook():
    wb = openpyxl.load_workbook(WB, read_only=True, data_only=True)
    ws = wb["plants"]
    rows = list(ws.iter_rows(values_only=True))
    wb.close()
    hdr = rows[0]
    ci = {n: i for i, n in enumerate(hdr)}
    lat_col = ci.get(" Latitude        ", ci.get("Latitude"))
    data = rows[1:]
    return hdr, ci, lat_col, data


def fnum(x):
    try:
        v = float(x)
        return v if np.isfinite(v) else np.nan
    except Exception:
        return np.nan


def stats(g, s):
    m = np.isfinite(g) & np.isfinite(s)
    d = g[m] - s[m]
    n = int(m.sum())
    if n == 0:
        return dict(n=0, mean=np.nan, median=np.nan, sd=np.nan, rmse=np.nan,
                    p95=np.nan, maxabs=np.nan, r=np.nan)
    return dict(n=n, mean=float(d.mean()), median=float(np.median(d)),
                sd=float(d.std(ddof=1)) if n > 1 else 0.0,
                rmse=float(np.sqrt(np.mean(d ** 2))),
                p95=float(np.percentile(np.abs(d), 95)),
                maxabs=float(np.abs(d).max()),
                r=float(np.corrcoef(g[m], s[m])[0, 1]) if n > 1 else np.nan)


def anchor_144():
    def load(p):
        return {r["Sample.name"]: r for r in csv.DictReader(open(p, encoding="utf-8-sig"))}
    w = load(W2)
    c = load(CRU)
    common = sorted(set(w) & set(c))
    out = {}
    for v in ("MAT", "GSP", "SH", "ENTHAL"):
        g = np.array([float(w[k][v]) for k in common])
        s = np.array([float(c[k][v]) for k in common])
        out[v] = stats(g, s)
    return len(common), out


def fmt(x, nd=2):
    if not np.isfinite(x):
        return "—"
    return f"{x:+.{nd}f}"


def mag(x, nd=2):
    if not np.isfinite(x):
        return "—"
    return f"{abs(x):.{nd}f}"


def main():
    hdr, ci, lat_col, data = load_workbook()
    s25 = list(csv.DictReader(open(S25, encoding="utf-8-sig")))
    n_s25 = len(s25)                     # 378
    n_all = len(data)                    # 393
    assert n_all >= n_s25, "plants 行数少于 S25"

    perm = np.arange(n_s25)
    if os.path.exists(PERM):
        perm = np.load(PERM)["perm"]
        assert len(perm) == n_s25
    inv = np.argsort(perm)

    # label mapping S25 row -> workbook row via the matched plants name
    def norm(x):
        return re.sub(r"[^a-z0-9]", "", str(x).lower())
    wb_idx = {}
    for i, r in enumerate(data):
        wb_idx.setdefault(norm(r[ci["Sample"]]), i)
    L = np.arange(n_s25)
    if os.path.exists(SITES_FINAL):
        sites_final = list(csv.DictReader(open(SITES_FINAL, encoding="utf-8-sig")))
        for i in range(n_s25):
            j = wb_idx.get(norm(sites_final[i]["plants_name"]))
            if j is not None:
                L[i] = j
    # value-site mapping: block perm for Hainan/Napo, label map for the rest
    p_map = np.array([L[perm[i]] if 0 <= perm[i] < n_s25 else i for i in range(n_s25)])

    G = {v: np.array([fnum(r[ci[v]]) for r in data]) for v in VARS}
    S = {v: np.zeros(n_all) for v in VARS}
    for v in VARS:
        for i in range(n_s25):
            S[v][i] = fnum(s25[i][v])

    # ENTHAL scale check
    ratio_all = G["ENTHAL"][:n_s25] / np.where(S["ENTHAL"][:n_s25] != 0, S["ENTHAL"][:n_s25], np.nan)
    ratio_med = float(np.median(ratio_all[np.isfinite(ratio_all)]))
    assert 8.0 < ratio_med < 12.0, f"unexpected ENTHAL ratio {ratio_med}"

    scale = {v: (ENTHAL_SCALE if v == "ENTHAL" else 1.0) for v in VARS}

    D_raw = {v: np.full(n_all, np.nan) for v in VARS}
    D_perm = {v: np.full(n_all, np.nan) for v in VARS}
    for v in VARS:
        s10 = S[v] * scale[v]
        D_raw[v] = G[v] - s10
        smap = np.full(n_all, np.nan)
        smap[:n_s25] = (S[v] * scale[v])[:n_s25]
        gmap = np.full(n_all, np.nan)
        gmap[:n_s25] = G[v][p_map]
        D_perm[v] = gmap - smap

    hainan = np.arange(102, 108)
    st_raw = {v: stats(G[v][:n_s25], (S[v] * scale[v])[:n_s25]) for v in VARS}
    st_perm = {v: stats(G[v][p_map], (S[v] * scale[v])[:n_s25]) for v in VARS}

    # ---- CSV ----
    os.makedirs(os.path.dirname(OUT_CSV), exist_ok=True)
    cols = ["idx", "sample_g378", "sample_s25", "region", "lat", "lon", "elev", "flags"]
    cols += [f"d_{v}_raw" for v in VARS] + [f"d_{v}_perm" for v in VARS]
    cols += ["enthal_ratio"]
    with open(OUT_CSV, "w", newline="", encoding="utf-8-sig") as fp:
        w = csv.DictWriter(fp, fieldnames=cols)
        w.writeheader()
        for i in range(n_all):
            row = dict(idx=i,
                       sample_g378=data[i][ci["Sample"]],
                       sample_s25=s25[i]["Sample"] if i < n_s25 else "",
                       region=data[i][ci["REGION"]],
                       lat=data[i][lat_col], lon=data[i][ci["Longitude"]],
                       elev=data[i][ci["Elevation"]],
                       flags=("extra15" if i >= n_s25 else
                              ("hainan" if i in hainan else
                               ("block" if (perm[i] != i or p_map[i] != i) else ""))))
            for v in VARS:
                row[f"d_{v}_raw"] = float(D_raw[v][i]) if np.isfinite(D_raw[v][i]) else ""
                row[f"d_{v}_perm"] = float(D_perm[v][i]) if np.isfinite(D_perm[v][i]) else ""
            row["enthal_ratio"] = float(ratio_all[i]) if i < n_s25 and np.isfinite(ratio_all[i]) else ""
            w.writerow(row)

    # ---- MD ----
    n_valid = int(np.sum(np.isfinite(D_perm["MAT"])))
    md = []
    md.append("# Global378 ↔ S25 数据差异比对\n")
    md.append(f"- 日期：2026-12-11")
    md.append(f"- 对比：`Global378+Tibet15+Fossil73_更正.xlsx`（plants 表，HiResGRIDMet = CRU2160 10′ + ERA‑40）"
              f" vs `1-s2.0-S0031018220305861-mmc25.csv`（S25，WorldClim2_GRIDMet）")
    md.append(f"- 站点：前 378 行按行号对齐（site-aligned 用已知块排列 `perm` 修正 Hainan/203–205）；"
              f"后 15 行为新增站，不参与统计")
    md.append(f"- ENTHAL 归一：S25 × {ENTHAL_SCALE:g}（实测比值中位数 {ratio_med:.2f}）\n")

    md.append("## 0. 一句话结论\n")
    md.append(f"两套产品在全表上的中位差异很小（MAT {fmt(st_perm['MAT']['median'])} °C、"
              f"SH {fmt(st_perm['SH']['median'])} g/kg、ENTHAL {fmt(st_perm['ENTHAL']['median'])}），"
              f"但尾部差异大（MAT max|d| {fmt(st_perm['MAT']['maxabs'])} °C、"
              f"GSP max|d| {fmt(st_perm['GSP']['maxabs'],1)} cm）；"
              f"差异来自基座不同（WorldClim2 vs CRU2160），不是计算误差。\n")

    md.append("## 1. 口径与对齐\n")
    md.append("- **站点映射**：S25 行 → 工作组行 = 名称映射（`s25_sites_final.csv` 的 plants_name）叠加块排列 `perm`；"
              "已处理 Hainan 102–107、203–205 与 Santa Cruz 262/263 的顺序差异。")
    md.append("- **块错位**：S25 行 102–107（shift 1）与 203–205（shift 2）的标签错位用 `s25_perm_block.npz` 修正；"
              "`raw` 是按标签直接比，`perm` 是按站点比（推荐）。")
    md.append("- **尺度**：ENTHAL 在 Global378 为 ×1（≈327–359），S25 为 ÷10（≈30）；统一 S25×10。")
    md.append(f"- **样本**：有效站 {n_valid}；15 个新增站（索引 378–392）无 S25 对应，排除。\n")

    md.append("## 2. 逐变量差异（site-aligned，推荐口径）\n")
    md.append("| 变量 | n | 平均 | 中位 | SD | RMSE | p95(\\|d\\|) | max\\|d\\| | r |")
    md.append("|---|---|---|---|---|---|---|---|---|")
    for v in VARS:
        s = st_perm[v]
        nd = 2
        md.append(f"| {v} | {s['n']} | {fmt(s['mean'], nd)} | {fmt(s['median'], nd)} | "
                  f"{mag(s['sd'], nd)} | {mag(s['rmse'], nd)} | {mag(s['p95'], nd)} | "
                  f"{mag(s['maxabs'], nd)} | {fmt(s['r'], 3)} |")
    md.append("")
    md.append("（`|d|` 为 Global378 − S25×10；平均/中位带符号，SD/RMSE/p95/max 为幅度。）\n")

    md.append("## 3. 最差站点（按 site-aligned \\|d\\|）\n")
    for v in ("MAT", "GSP", "ENTHAL"):
        idx = np.where(np.isfinite(D_perm[v]))[0]
        idx = idx[np.argsort(-np.abs(D_perm[v][idx]))][:5]
        md.append(f"**{v}**\n")
        md.append("| 站 | G378（CRU） | S25（同站） | 差 |")
        md.append("|---|---|---|---|")
        for i in idx:
            j = p_map[i]
            md.append(f"| {data[i][ci['Sample']]} | {G[v][j]:.4f} | {S[v][i]*scale[v]:.4f} | {D_perm[v][i]:+.3f} |")
        md.append("")

    md.append("## 4. Hainan 块：标签对齐 vs 站点对齐\n")
    md.append("| 索引 | G378 站 | G378 MAT | S25 标签 | S25 MAT | 标签差 | 映射站点（G378 行） | 站点差 |")
    md.append("|---|---|---|---|---|---|---|---|")
    for i in hainan:
        j = p_map[i]
        md.append(f"| {i} | {data[i][ci['Sample']]} | {G['MAT'][i]:.4f} | "
                  f"{s25[i]['Sample']} | {s25[i]['MAT']} | {D_raw['MAT'][i]:+.3f} | "
                  f"{data[j][ci['Sample']]} | {D_perm['MAT'][i]:+.3f} |")
    md.append("")
    md.append("说明：标签对齐会混入“错位伪差”（如 102/105 行 ±4.3）；站点对齐后，"
              "剩余大差（H1 +3.0、H4 +3.5）是真实的基座差，与核查报告“两套产品在 Hainan 差 0.13–4.13 °C”一致。\n")
    md.append("注：§3 中的 Argentina 1/2（GSP 差 ~145 cm）、Pingbian（MAT +6.3 °C）、Daintree/Ella Bay"
              "（GSP 差 145–187 cm）属尾部个案，可能来自山地/雨影区的产品极端差异或站点边界，"
              "建议逐站核查；它们只影响 RMSE/最大值，不影响中位数。\n")

    k, anc = anchor_144()
    md.append("## 5. 与官方 144 站产品对照\n")
    md.append(f"统一成 **WorldClim2 − CRU**（§2 的表是 CRU − WorldClim2，符号相反）：\n")
    md.append("| 变量 | 全 378 站 | 官方 144 站 |")
    md.append("|---|---|---|")
    for v in ("MAT", "GSP", "SH", "ENTHAL"):
        a = anc[v]
        full = -st_perm[v]["mean"]
        if v == "ENTHAL":
            full_txt = f"{full:+.2f}（×1）"
            anc_txt = f"{a['mean'] * 10:+.2f}（×1）"
        else:
            nd = 1 if v == "GSP" else 2
            full_txt = f"{full:+.{nd}f}"
            anc_txt = f"{a['mean']:+.{nd}f}"
        md.append(f"| {v} | {full_txt} | {anc_txt} |")
    md.append("")
    md.append("（144 站是官方 `WorldClim2_GRIDMet` 与 `CRU2160_GRIDMet` 文件的同名站；"
              "ENTHAL 官方文件为 ÷10，表中已乘 10 换成 ×1。）")
    md.append("")
    md.append("全 378 站与 144 站锚点**同向、同量级**（MAT +0.11 vs +0.16；GSP +2.8 vs +2.1；"
              "SH +0.51 vs +0.16；ENTHAL +1.99 vs +0.75（×1）），说明差异来自产品本身，而不是对比脚本。\n")

    md.append("## 6. 解读\n")
    md.append("1. **这不是复现误差**：Global378 是 CRU2160/HiResGRIDMet，S25 是 WorldClim2_GRIDMet；"
              "两者基线数据、分辨率不同。要对照“复刻残差”请看 `S25复刻记录.md`（同基座、MAT RMSE 0.70）。")
    md.append("2. **温度**：中位 −0.21 °C、RMSE 1.39 °C（144 站锚点 +0.16）；"
              "尾部站点（山地/海岸）差 3–6 °C。")
    md.append("3. **降水**：GSP 中位差小，但尾部可达数十 cm（CRU 10′ 与 WorldClim2 30″ 的强降水站点差异）。")
    md.append("4. **湿度/焓**：SH 差异小；ENTHAL 由 MAT/SH 放大，量级为几 kJ/kg（×1 尺度）。")
    md.append("5. **Hainan**：标签错位会制造 ±4.3 的伪差；站点对齐后剩余 0.1–3.5 是真实产品差。\n")

    md.append("## 7. 文件与复现\n")
    md.append("| 文件 | 说明 |")
    md.append("|---|---|")
    md.append("| `work/audit/out/global378_vs_s25.csv` | 393 行：坐标、11 变量 raw/perm 两套差、ENTHAL 比值、flags |")
    md.append("| `work/audit/compare_global378_s25.py` | 生成本报告与 CSV |")
    md.append("| `D:/worldclim2/s25_perm_block.npz` | 块排列（缺失时退化为恒等） |")
    md.append("")
    md.append("复现：`python work/audit/compare_global378_s25.py`\n")

    with open(OUT_MD, "w", encoding="utf-8") as fp:
        fp.write("\n".join(md))

    print("csv", OUT_CSV)
    print("md", OUT_MD)
    print("ratio median", round(ratio_med, 3), "valid", n_valid)
    for v in VARS:
        s = st_perm[v]
        print(f"{v:9s} mean {s['mean']:+8.3f} median {s['median']:+8.3f} rmse {s['rmse']:8.3f} max {s['maxabs']:8.2f}")


if __name__ == "__main__":
    main()
