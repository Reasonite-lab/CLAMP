# S25 完整气候预测 EXE

`S25_CLAMP_Climate.exe` 从样品坐标和海拔开始，自动提取 12 个月的 WorldClim 2.0 温度、降水和水汽压，提取 WorldClim 格点高程与 ERA-40 月递减率，最后输出 11 项 CLAMP 气候变量。

旧的 `S25_Temperature_Lapse.exe` 仍保留，用于已经准备好月温度 CSV 的温度订正。新任务应优先使用完整 EXE。

## 1. 数据目录

EXE 不把全球栅格打包进程序。WorldClim 压缩包体积很大，程序运行时从 `--data-root` 读取。默认目录是 `D:\worldclim2`。目录中需要有以下文件。

```text
tavg_30s.zip
prec_30s.zip
vapr_30s.zip
wc21_elev_30s.zip       或 wc21_elev.tif
era40_fields.npz
```

这些文件对应本次复现使用的 WorldClim 2.0 30 秒月栅格和已经构建好的 ERA-40 月递减率场。程序按像元中心做四点双线性提取。WorldClim 温度单位是 °C，降水是 mm，水汽压是 kPa。

## 2. 输入 CSV

最少需要 `sample,lat,lon`。如果有样品海拔，使用 `site_elev_m`。也接受 `elev_m`、`elevation_m` 或 `elev` 作为同义列名。

```csv
sample,lat,lon,site_elev_m
Baisha Hainan,18.826,109.215,309
Allens Park Colorado,40.19,-105.52,2575
Haligu 3 Lijiang,27.002,100.188,3105
coordinate_only_demo,18.742,108.838,
```

`site_elev_m` 留空时，程序采用坐标处的 WorldClim 格点高程，因而高程差为零。这适合只想得到格点气候的情况。古环境样品或现代站点应尽量填入实际样品海拔。

仓库中的 `example_coordinates.csv` 可直接试跑。

## 3. 运行

```bat
S25_CLAMP_Climate.exe ^
  --input example_coordinates.csv ^
  --output climate_result.csv ^
  --data-root D:\worldclim2
```

把 12 个月的输入栅格、ERA-40 递减率和站点订正温度也写入输出时，加上 `--include-monthly`。

```bat
S25_CLAMP_Climate.exe --input example_coordinates.csv --output climate_result_monthly.csv --data-root D:\worldclim2 --include-monthly
```

查看公式和海拔划分依据。

```bat
S25_CLAMP_Climate.exe --describe
```

## 4. 计算链

对第 `m` 个月，程序先提取格点温度 `T_grid(m)`、格点高程 `h_grid` 和 ERA-40 月递减率 `Gamma_ERA40(m)`。最新 S25 经验订正为

```text
L_S25(m) = 0.03535485 × Gamma_ERA40(m) + 1.41001133   K/km
T_site(m) = T_grid(m) + 0.07709488
             − L_S25(m) × (site_elev_m − h_grid) / 1000
```

再由 12 个月站点温度、降水和水汽压计算

```text
MAT, WMMT, CMMT, GROWSEAS,
GSP, MMGSP, Three_WET, Three_DRY,
RH, SH, ENTHAL
```

其中 `ENTHAL` 使用已经确定的 H2/10 口径。`SH` 使用站点标准大气压，`RH` 使用逐月饱和水汽压与水汽压计算。

## 5. 递减率和高海拔样品

不同递减率有两个来源。首先，ERA-40 给出每个坐标和月份的局地 `Gamma_ERA40`，所以一个样品的 12 个月递减率可以不同。其次，S25 经验式只在原有样品分布内经过标定，高海拔样品属于稀疏外推，需要单独标记和复核。

当前 S25 样品中，海拔低于 2000 m 的样品构成主体，2000–3000 m 的样品较少，3000 m 以上只有少量样品。因此程序采用以下质量控制边界。

| 类别 | 海拔 | `latest` 默认处理 | `high-altitude-safe` 处理 |
|---|---:|---|---|
| `core` | `< 2000 m` | S25 连续经验式 | S25 连续经验式 |
| `high` | `2000–3000 m` | S25 连续经验式并标记外推 | 直接使用当地 ERA-40 月递减率 |
| `very_high` | `>= 3000 m` | S25 连续经验式并提示复核 | 直接使用当地 ERA-40 月递减率 |

`2000 m` 和 `3000 m` 是根据现有 S25 海拔分布设置的质量控制边界，不是重新拟合出的物理突变点。默认 `latest` 保持当前 S25 复现公式连续，便于和原结果比较。高海拔样品需要更保守的物理敏感性分析时，使用

```bat
S25_CLAMP_Climate.exe --input example_coordinates.csv --output climate_high_safe.csv --data-root D:\worldclim2 --strategy high-altitude-safe
```

输出中的 `lapse_class`、`rate_source`、`s25_lapse_mean_k_per_km`、`selected_lapse_mean_k_per_km` 和 `local_era40_lapse_mean_k_per_km` 用于审计每一行实际采用的递减率。

## 6. ERA-40 经度模式

默认 `legacy` 模式保持当前 S25 标定的旧经度处理，适合复刻已经核对过的 S25 表。ERA-40 文件本身使用 0–360° 经度。对新的全球坐标，尤其是西经样品，可以使用

```bat
S25_CLAMP_Climate.exe --input example_coordinates.csv --output climate_wrap360.csv --data-root D:\worldclim2 --era-longitude-mode wrap360
```

`wrap360` 会把负经度转换到 0–360° 后进行 ERA-40 双线性采样。它是全球坐标敏感性检查模式，和旧 S25 表的严格复现模式应分开记录。

## 7. 输出和限制

默认输出一行一个样品，包含坐标、站点海拔、格点海拔、海拔差、递减率分层、11 项变量和 `status`。遇到海岸或海洋像元的 nodata 时，相关变量留空并在 `status` 中列出原因。

本程序提供的是公开 WorldClim 2.0、ERA-40 和当前 S25 经验校准下的完整可复现链。S25 原始作者未公开的站点高程、像元选择和逐月中间值仍可能造成 GSP、RH 等变量与发表表格存在差异。

## 8. GitHub 下载的 EXE 分片

GitHub 仓库中的完整 EXE 为 35.6 MB。由于当前上传接口对单个二进制 Blob 有传输限制，仓库同时提供 `S25_CLAMP_Climate.exe.part01` 到 `part36` 和 `join_S25_CLAMP_Climate.ps1`。把 36 个分片和合并脚本放在同一目录，在 PowerShell 中运行

```powershell
Set-ExecutionPolicy -Scope Process Bypass
.\join_S25_CLAMP_Climate.ps1
```

脚本会生成 `S25_CLAMP_Climate.exe` 并打印 SHA-256。期望值是

```text
5977ADAE1D5E5432EBEB2AC227ED999B56FD882D582F58D0870337AE077CC47E
```

本地工作目录中的 `S25_CLAMP_Climate.exe` 已经是合并后的独立文件。


