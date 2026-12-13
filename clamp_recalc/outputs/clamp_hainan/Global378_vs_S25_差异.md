# Global378 ↔ S25 数据差异比对

- 日期：2026-12-11
- 对比：`Global378+Tibet15+Fossil73_更正.xlsx`（plants 表，HiResGRIDMet = CRU2160 10′ + ERA‑40） vs `1-s2.0-S0031018220305861-mmc25.csv`（S25，WorldClim2_GRIDMet）
- 站点：前 378 行按行号对齐（site-aligned 用已知块排列 `perm` 修正 Hainan/203–205）；后 15 行为新增站，不参与统计
- ENTHAL 归一：S25 × 10（实测比值中位数 9.95）

## 0. 一句话结论

两套产品在全表上的中位差异很小（MAT -0.21 °C、SH -0.30 g/kg、ENTHAL -1.43），但尾部差异大（MAT max|d| +6.34 °C、GSP max|d| +187.3 cm）；差异来自基座不同（WorldClim2 vs CRU2160），不是计算误差。

## 1. 口径与对齐

- **站点映射**：S25 行 → 工作组行 = 名称映射（`s25_sites_final.csv` 的 plants_name）叠加块排列 `perm`；已处理 Hainan 102–107、203–205 与 Santa Cruz 262/263 的顺序差异。
- **块错位**：S25 行 102–107（shift 1）与 203–205（shift 2）的标签错位用 `s25_perm_block.npz` 修正；`raw` 是按标签直接比，`perm` 是按站点比（推荐）。
- **尺度**：ENTHAL 在 Global378 为 ×1（≈327–359），S25 为 ÷10（≈30）；统一 S25×10。
- **样本**：有效站 378；15 个新增站（索引 378–392）无 S25 对应，排除。

## 2. 逐变量差异（site-aligned，推荐口径）

| 变量 | n | 平均 | 中位 | SD | RMSE | p95(\|d\|) | max\|d\| | r |
|---|---|---|---|---|---|---|---|---|
| MAT | 378 | -0.11 | -0.21 | 1.39 | 1.39 | 3.00 | 6.34 | +0.983 |
| WMMT | 378 | +0.18 | +0.06 | 1.69 | 1.69 | 3.71 | 6.53 | +0.946 |
| CMMT | 378 | -0.56 | -0.40 | 1.17 | 1.30 | 2.75 | 5.36 | +0.995 |
| GROWSEAS | 378 | -0.16 | +0.00 | 0.78 | 0.79 | 1.58 | 5.83 | +0.971 |
| GSP | 378 | -2.84 | -0.86 | 27.00 | 27.11 | 55.91 | 187.26 | +0.941 |
| MMGSP | 378 | -0.18 | -0.06 | 2.33 | 2.33 | 4.86 | 15.61 | +0.952 |
| Three_WET | 378 | -0.56 | -0.03 | 12.85 | 12.84 | 24.76 | 92.70 | +0.952 |
| Three_DRY | 378 | +0.43 | +0.11 | 4.14 | 4.16 | 7.33 | 26.78 | +0.962 |
| RH | 378 | +1.17 | +1.43 | 6.31 | 6.41 | 13.12 | 22.90 | +0.862 |
| SH | 378 | -0.51 | -0.30 | 0.99 | 1.11 | 2.27 | 3.81 | +0.960 |
| ENTHAL | 378 | -1.99 | -1.43 | 4.44 | 4.86 | 9.74 | 18.76 | +0.976 |

（`|d|` 为 Global378 − S25×10；平均/中位带符号，SD/RMSE/p95/max 为幅度。）

## 3. 最差站点（按 site-aligned \|d\|）

**MAT**

| 站 | G378（CRU） | S25（同站） | 差 |
|---|---|---|---|
| Pingbian, Yunnan, China | 20.5330 | 14.1900 | +6.343 |
| Toro Negro, Puerto Rico | 22.7700 | 17.8549 | +4.915 |
| Gongshan, Yunnan, China | 10.6070 | 15.0897 | -4.483 |
| Zhenyuang 11, Yunnan, China | 16.4770 | 12.0756 | +4.401 |
| Lijiang 5, Yunnan, China | 11.8510 | 7.7978 | +4.053 |

**GSP**

| 站 | G378（CRU） | S25（同站） | 差 |
|---|---|---|---|
| Daintree NP, Australia | 149.0310 | 336.2906 | -187.260 |
| Argentina 2 | 164.6130 | 17.7633 | +146.850 |
| Ella Bay NP, USA | 345.6140 | 199.6127 | +146.001 |
| Argentina 1 | 163.9070 | 19.0910 | +144.816 |
| Wooroonoran NP, Australia | 263.8440 | 407.3297 | -143.486 |

**ENTHAL**

| 站 | G378（CRU） | S25（同站） | 差 |
|---|---|---|---|
| Gongshan, Yunnan, China | 304.1300 | 322.8920 | -18.762 |
| Sorata, Bolivia | 301.9900 | 319.0640 | -17.074 |
| Pingbian, Yunnan, China | 344.2800 | 328.1140 | +16.166 |
| Zhenyuang 9, Yunnan, China | 327.3400 | 342.8220 | -15.482 |
| Zhenyuan, Yunnan, China | 328.6600 | 341.7250 | -13.065 |

## 4. Hainan 块：标签对齐 vs 站点对齐

| 索引 | G378 站 | G378 MAT | S25 标签 | S25 MAT | 标签差 | 映射站点（G378 行） | 站点差 |
|---|---|---|---|---|---|---|---|
| 102 | Hainan Island, China | 24.4129 | Hainan Island - Mangrove | 19.9737 | +4.439 | Hainan Island 1, China | +2.993 |
| 103 | Hainan Island 1, China | 22.9670 | Hainan Island 1 | 21.0656 | +1.901 | Hainan Island 2, China | +1.699 |
| 104 | Hainan Island 2, China | 22.7650 | Hainan Island 2 | 22.6235 | +0.142 | Hainan Island 3, China | +0.838 |
| 105 | Hainan Island 3, China | 23.4620 | Hainan Island 3 | 19.1218 | +4.340 | Hainan Island 4, China | +3.519 |
| 106 | Hainan Island 4, China | 22.6410 | Hainan Island 4 | 24.5849 | -1.944 | Hainan Island 5, China | -0.223 |
| 107 | Hainan Island 5, China | 24.3620 | Hainan Island 5 | 24.2932 | +0.069 | Hainan Island, China | +0.120 |

说明：标签对齐会混入“错位伪差”（如 102/105 行 ±4.3）；站点对齐后，剩余大差（H1 +3.0、H4 +3.5）是真实的基座差，与核查报告“两套产品在 Hainan 差 0.13–4.13 °C”一致。

注：§3 中的 Argentina 1/2（GSP 差 ~145 cm）、Pingbian（MAT +6.3 °C）、Daintree/Ella Bay（GSP 差 145–187 cm）属尾部个案，可能来自山地/雨影区的产品极端差异或站点边界，建议逐站核查；它们只影响 RMSE/最大值，不影响中位数。

## 5. 与官方 144 站产品对照

统一成 **WorldClim2 − CRU**（§2 的表是 CRU − WorldClim2，符号相反）：

| 变量 | 全 378 站 | 官方 144 站 |
|---|---|---|
| MAT | +0.11 | +0.16 |
| GSP | +2.8 | +2.1 |
| SH | +0.51 | +0.16 |
| ENTHAL | +1.99（×1） | +0.75（×1） |

（144 站是官方 `WorldClim2_GRIDMet` 与 `CRU2160_GRIDMet` 文件的同名站；ENTHAL 官方文件为 ÷10，表中已乘 10 换成 ×1。）

全 378 站与 144 站锚点**同向、同量级**（MAT +0.11 vs +0.16；GSP +2.8 vs +2.1；SH +0.51 vs +0.16；ENTHAL +1.99 vs +0.75（×1）），说明差异来自产品本身，而不是对比脚本。

## 6. 解读

1. **这不是复现误差**：Global378 是 CRU2160/HiResGRIDMet，S25 是 WorldClim2_GRIDMet；两者基线数据、分辨率不同。要对照“复刻残差”请看 `S25复刻记录.md`（同基座、MAT RMSE 0.70）。
2. **温度**：中位 −0.21 °C、RMSE 1.39 °C（144 站锚点 +0.16）；尾部站点（山地/海岸）差 3–6 °C。
3. **降水**：GSP 中位差小，但尾部可达数十 cm（CRU 10′ 与 WorldClim2 30″ 的强降水站点差异）。
4. **湿度/焓**：SH 差异小；ENTHAL 由 MAT/SH 放大，量级为几 kJ/kg（×1 尺度）。
5. **Hainan**：标签错位会制造 ±4.3 的伪差；站点对齐后剩余 0.1–3.5 是真实产品差。

## 7. 文件与复现

| 文件 | 说明 |
|---|---|
| `work/audit/out/global378_vs_s25.csv` | 393 行：坐标、11 变量 raw/perm 两套差、ENTHAL 比值、flags |
| `work/audit/compare_global378_s25.py` | 生成本报告与 CSV |
| `D:/worldclim2/s25_perm_block.npz` | 块排列（缺失时退化为恒等） |

复现：`python work/audit/compare_global378_s25.py`
