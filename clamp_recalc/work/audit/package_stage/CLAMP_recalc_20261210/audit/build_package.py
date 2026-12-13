# -*- coding: utf-8 -*-
"""Build the CLAMP recalculation program package (staging + README + zip)."""
import os
import shutil
import zipfile

ROOT = r"C:/Users/ASUS/Documents/ChatGPT/clamp"
STAGE = os.path.join(ROOT, "work", "audit", "package_stage", "CLAMP_recalc_20261210")
ZIP = os.path.join(ROOT, "outputs", "clamp_hainan", "CLAMP_复算程序包_20261210.zip")

DESC = {
    # audit/
    "audit/common.py": "共享路径、工作簿/站点源文件读取辅助",
    "audit/grib1.py": "极简 GRIB1 解码器（simple packing；规则网格与 Gaussian 网格）",
    "audit/check_workbook.py": "逐条复演工作簿公式，与 v1 缓存值比对（922/855/0）",
    "audit/check_physics.py": "numpy 独立重算，与工作簿最大差 2.8e−14",
    "audit/check_grib.py": "由两个 GRIB 重推 Γ、模式气压与高程，与工作簿输入列比对",
    "audit/check_docx.py": "核对详解文档表格与关键文字数值（276 项）",
    "audit/check_enthalpy.py": "ENTHAL 口径核验：官方 144 站、Global378、拟合式",
    "audit/check_enthalpy_image.py": "按用户给定的 Forest 式复算并校验",
    "audit/compare_formula_tables.py": "用用户公式计算 Global378 与海南两表并比对",
    "audit/check_enthalpy_h2.py": "H2 公式在海南月值与 Global378 的残差",
    "audit/compare_s25_all.py": "S25 全 11 变量流水线与逐项残差",
    "audit/compare_wc20.py": "WorldClim 2.0 vs 2.1 与 S25 的对比",
    "audit/s25_lapse.py": "海南 6 站 Γ_eff 反推与候选递减策略对比",
    "audit/s25_temperature_strategy.py": "经验温度策略拟合（b/a/c 三参数）",
    "audit/apply_s25_temperature_strategy.py": "把经验温度策略回代到 11 变量全链",
    "audit/download_wc20.py": "下载 WorldClim 2.0 tavg（断点续传）",
    "audit/download_wc20_more.py": "下载 WorldClim 2.0 prec / vapr",
    "audit/download_wc21_elev.py": "下载 WorldClim 2.1 全球 30″ 高程",
    "audit/extract_wc20_hainan.py": "提取海南窗口并对比 2.0 / 2.1",
    "audit/extract_wc20_all.py": "378 站逐月 tavg / prec / vapr 提取（双线性/最近/floor）",
    "audit/build_era40_fields.py": "由 GRIB 构建月 Γ 与模式面 P/H 场（era40_fields.npz）",
    "audit/check_temp_s25.py": "温度链验证（MAT / WMMT / CMMT）",
    "audit/refine_sites.py": "名称 + 气候指派确定站点顺序",
    "audit/block_perm.py": "连续块旋转错位自动检测",
    "audit/apply_block_perm.py": "应用块旋转并回代 11 变量、输出结果表",
    "audit/make_clamp_deck.py": "生成《CLAMP 复算与 S25 复刻》讲解 PPT",
    "audit/build_package.py": "打包脚本：生成 README、requirements 与 ZIP（可重跑）",
    # tools/
    "tools/verify_h0.py": "早期工作簿 H0 口径逐月复算",
    "tools/verify_interp.py": "插值权重复核",
    "tools/verify_h2.py": "H2 公式对工作簿/Global378 的复核",
    "tools/fix_workbook.py": "把工作簿湿焓口径改为官方 H2/10（K 基准）",
    "tools/verify_fix.py": "重读修补后的工作簿，确认公式落盘",
    "tools/verify_fix2.py": "核对工作簿「口径与来源」表",
    "tools/verify_fix3.py": "核对两个工作簿版本的差异",
    "tools/calc_all.py": "H2 与年值批量计算小工具",
    "tools/calc_new_values.py": "计算文档重写所需的新数值",
    "tools/fix_docx.py": "按 2026-12-08 定案口径重写详解文档",
    "tools/verify_docx.py": "校验重写后文档的数值一致性",
    "tools/verify_math.py": "校验文档公式（OMML）",
    "tools/dump_docx.py": "导出详解文档段落与表格（定位修改点）",
    "tools/dump_docx2.py": "导出文档表格/段落（辅助）",
    "tools/dump_docx3.py": "导出文档公式所在段落",
    "tools/dump_math.py": "导出文档 OMML 公式",
    "tools/peek_cols.py": "查看工作簿列内容",
    "tools/peek_ref.py": "查看参考数据与全精度逐月 H",
    "tools/peek_omml.py": "查看文档 OMML 结构",
    "tools/peek_runs.py": "查看文档文本 run 结构",
    "tools/pyshim/typing_extensions.py": "python-docx 在本机 Python 下的 typing_extensions 兼容垫片",
}

DATA_FILES = [
    "s25_sites.csv", "s25_sites_block.csv", "s25_sites_final.csv", "s25_sites_index.csv",
    "s25_sites_match.csv", "s25_sites_refined.csv",
    "WorldClim2_GRIDMet_3brAZ_11var.csv", "CRU2160_GRIDMet_3brAZ_11var.csv",
]

README = """# CLAMP 海南样点复算与 S25 复刻 · 程序包

- 版本：2026-12-10
- 内容：海南 6 站 11 项 CLAMP 气候参数复算、工作簿/文档/GRIB 核查、S25（WorldClim2_GRIDMet）378 站复刻的全部程序
- 配套文档：`海南样点_CLAMP气候参数计算详解.docx`、`数值结果核查报告.md`、`S25复刻记录.md`、`S25_11变量复现记录与代码.md`

## 1. 这个包能做什么

1. **复算**：用 WorldClim 2.1/2.0 栅格 + ERA-40 直减率，逐月计算 6 个海南站点的 MAT、WMMT、CMMT、GROWSEAS、GSP、MMGSP、Three_WET、Three_DRY、RH、SH、ENTHAL。
2. **核查**：逐条复演工作簿公式（922 条 / 855 格 0 差异）、独立物理重算（2.8e−14）、GRIB 原始输入复核（≤4.6e−13）、文档数值核对（276 项）。
3. **复刻**：把同一条链推广到 S25 的 378 站，确认基座为 WorldClim 2.0、修正两处块错位，得到 MAT 0.70 °C、SH 0.20、ENTHAL 0.087 的复现精度。

## 2. 目录结构

```
CLAMP_recalc_20261210/
├── README.md            # 本文件
├── requirements.txt     # Python 依赖
├── audit/               # 核心复算/核查/复刻程序（27 个 .py，含打包脚本）
├── tools/               # 工作簿/文档辅助脚本（20 个 .py）+ pyshim/
├── data/                # 小型输入表（S25 站点表、官方校准 CSV）
└── results/             # 小型结果表（核查/复刻输出 CSV）
```

## 3. 环境

- 本机使用的 Python（bundled）：
  `C:/Users/ASUS/.dsh/dsh-runtimes/dsh-primary-runtime/dependencies/python/python.exe`
- 安装依赖：

```bash
python -m pip install -r requirements.txt
```

- 主要依赖：numpy、openpyxl、rasterio、tifffile、imagecodecs、python-docx、python-pptx、scipy。

## 4. 外部数据（不入包，需另行准备）

| 数据 | 位置 / 获取方式 | 大小 | 用途 |
|---|---|---|---|
| S25 气候表 | `C:/Users/ASUS/Downloads/1-s2.0-S0031018220305861-mmc25.csv` | 38 KB | 复刻目标（378 站 11 变量） |
| plants 站点表 | `C:/Users/ASUS/Documents/ChatGPT/new/repo2/Global378+Tibet15+Fossil73_更正.xlsx` | 数 MB | 坐标、海拔 |
| 复算工作簿 | `outputs/clamp_hainan/海南样点_CLAMP复算.xlsx` | 数 MB | 核查对象 |
| 详解文档 | `outputs/clamp_hainan/海南样点_CLAMP气候参数计算详解.docx` | 数 MB | 核对对象 |
| ERA-40 T/Z | `outputs/clamp_hainan/ERA40_1970-2000_T_Z_925-850-700hPa.grib` | 47 MB | 月直减率 Γ |
| ERA-40 LNSP/ZS | `outputs/clamp_hainan/ERA40_1970-2000_LNSP_ZS.grib` | 49 MB | 模式气压/高程 |
| WorldClim 2.0 tavg | `https://geodata.ucdavis.edu/climate/worldclim/2_0/cur/tavg_30s.zip` | 1.68 GB | 温度基座 |
| WorldClim 2.0 prec | `https://geodata.ucdavis.edu/climate/worldclim/2_0/cur/prec_30s.zip` | 1.03 GB | 降水 |
| WorldClim 2.0 vapr | `https://geodata.ucdavis.edu/climate/worldclim/2_0/cur/vapr_30s.zip` | 282 MB | 水汽压 |
| WorldClim 2.1 elev | `https://geodata.ucdavis.edu/climate/worldclim/2_1/base/wc2.1_30s_elev.zip` | 338 MB | 格点高程 |
| WorldClim 2.1 瓦片 34 | `https://geodata.ucdavis.edu/climate/worldclim/2_1/tiles/tile/tile_34_wc2.1_30s_tavg.tif`（及 elev/prec） | 15–117 MB | 海南窗口/2.1 对比 |

下载后的缓存目录约定为 `D:/worldclim2/`（脚本中的 `BASE`）。

## 5. 运行顺序

### A. 工作簿 / 文档 / GRIB 核查

```bash
python audit/check_workbook.py     # 922 公式、855 格，输出 results/workbook_compare.csv
python audit/check_physics.py      # 独立重算
python audit/check_grib.py         # GRIB 输入复核，输出 results/grib_*.csv
python audit/check_docx.py         # 276 个文档数值
python tools/verify_h0.py          # 可选：早期 H0 口径
```

### B. 湿焓（ENTHAL）口径

```bash
python audit/check_enthalpy.py          # 官方 144 站 / Global378 / 拟合
python audit/compare_formula_tables.py  # 用户 Forest 式对比
python audit/check_enthalpy_h2.py       # H2 公式残差
python audit/check_enthalpy_image.py    # 用户公式校验
```

### C. S25 全量复刻（WorldClim 2.0）

```bash
# 1) 下载（D:/worldclim2）
python audit/download_wc20.py
python audit/download_wc20_more.py
python audit/download_wc21_elev.py
# 2) 提取 378 站逐月 tavg/prec/vapr
python audit/extract_wc20_all.py tavg prec vapr
# 3) 由 GRIB 构建 Γ 与模式 P/H 场
python audit/build_era40_fields.py
# 4) 全 11 变量对比（初版）
python audit/compare_s25_all.py
# 5) 块错位检测与应用
python audit/block_perm.py
python audit/apply_block_perm.py
# 可选：经验温度策略（改进线）
python audit/s25_lapse.py
python audit/s25_temperature_strategy.py
python audit/apply_s25_temperature_strategy.py
```

### D. 生成讲解 PPT

```bash
python audit/make_clamp_deck.py
```

## 6. 脚本清单

| 脚本 | 作用 |
|---|---|
{TABLE}

## 7. 关键结果（用于快速核对）

- 工作簿：922 条公式、855 个比对格、0 差异；独立重算最大差 2.8e−14。
- GRIB：72 个原始值，最大差 4.55e−13。
- 文档：276 个数值中 275 个一致（1 处舍入笔误 35.75→35.74）。
- S25 复刻（378 站）：MAT 偏差 +0.000 / RMSE 0.702；SH +0.052 / 0.202；ENTHAL +0.020 / 0.087；GSP −0.240 / 8.000；RH −0.740 / 4.318。

## 8. 已知限制

1. **绝对路径**：脚本按本机目录写死（`C:/Users/ASUS/Documents/ChatGPT/clamp/...`、`D:/worldclim2/`），换机需全局替换。
2. **大文件不入包**：GRIB、WorldClim zip、xlsx/docx/pptx 需按 §4 另行准备。
3. **GSP / RH 的剩余差异**：属站点像元与逐月温度的数据级差异；要逐位复刻需 CLAMP 的逐站坐标与逐月中间值（官网 scoresheets 已 404）。
4. `tools/` 中带 `pyshim` 的脚本（fix_docx/verify_docx 等）依赖 `tools/pyshim/typing_extensions.py`，运行时需把 `tools/` 加入 `sys.path`（脚本内已按相对路径处理，若移动目录需同步改）。

## 9. 复现注意

- 结果表由脚本写到 `work/audit/out/`；本包 `results/` 是打包时的快照，可作对照。
- `data/` 中的 S25 站点表是名称/气候指派后的版本；重新生成顺序：`refine_sites.py` → `block_perm.py` → `apply_block_perm.py`。
- 重新下载 WorldClim 后，`extract_wc20_all.py` 会覆盖 `D:/worldclim2/wc20_*.npz`。
"""


def main():
    if os.path.exists(STAGE):
        shutil.rmtree(STAGE)
    for d in ("audit", "tools", "tools/pyshim", "data", "results"):
        os.makedirs(os.path.join(STAGE, d), exist_ok=True)

    # copy audit scripts
    for name in sorted(os.listdir(os.path.join(ROOT, "work", "audit"))):
        if name.endswith(".py"):
            shutil.copy2(os.path.join(ROOT, "work", "audit", name),
                         os.path.join(STAGE, "audit", name))
    # copy tools
    for name in sorted(os.listdir(os.path.join(ROOT, "work"))):
        if name.endswith(".py"):
            shutil.copy2(os.path.join(ROOT, "work", name), os.path.join(STAGE, "tools", name))
    shutil.copy2(os.path.join(ROOT, "work", "pyshim", "typing_extensions.py"),
                 os.path.join(STAGE, "tools", "pyshim", "typing_extensions.py"))
    # data + results
    for name in DATA_FILES:
        shutil.copy2(os.path.join(ROOT, "work", "audit", "data", name),
                     os.path.join(STAGE, "data", name))
    for name in sorted(os.listdir(os.path.join(ROOT, "work", "audit", "out"))):
        if name.endswith(".csv"):
            shutil.copy2(os.path.join(ROOT, "work", "audit", "out", name),
                         os.path.join(STAGE, "results", name))

    # build script table from actual files
    rows = []
    for sub in ("audit", "tools"):
        for name in sorted(os.listdir(os.path.join(STAGE, sub))):
            if name.endswith(".py"):
                key = f"{sub}/{name}"
                assert key in DESC, f"missing description: {key}"
                rows.append(f"| `{key}` | {DESC[key]} |")
    # pyshim entry
    rows.append("| `tools/pyshim/typing_extensions.py` | python-docx 兼容垫片 |")

    readme = README.replace("{TABLE}", "\n".join(rows))
    with open(os.path.join(STAGE, "README.md"), "w", encoding="utf-8-sig") as f:
        f.write(readme)
    with open(os.path.join(STAGE, "requirements.txt"), "w", encoding="utf-8") as f:
        f.write("numpy\nopenpyxl\nrasterio\ntifffile\nimagecodecs\npython-docx\npython-pptx\nscipy\n")

    # zip
    os.makedirs(os.path.dirname(ZIP), exist_ok=True)
    with zipfile.ZipFile(ZIP, "w", zipfile.ZIP_DEFLATED) as z:
        for root, _, files in os.walk(STAGE):
            for name in files:
                full = os.path.join(root, name)
                rel = os.path.relpath(full, os.path.dirname(STAGE))
                z.write(full, rel)
    print("staged", STAGE)
    print("zip", ZIP, os.path.getsize(ZIP))
    print("scripts", len(rows))


if __name__ == "__main__":
    main()
