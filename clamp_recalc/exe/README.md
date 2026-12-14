# S25 温度递减率 EXE

`S25_Temperature_Lapse.exe` 是当前 S25 复现中最新温度修正方法的便携版。程序读取已经完成网格提取的 CSV，WorldClim 和 ERA-40 原始栅格继续放在数据目录中。这样 EXE 可以直接复制到其他 Windows 电脑使用。

## 1. 最新方法

对第 `m` 个月，先按下面公式计算有效递减率，单位是 K/km。

```text
L_S25(m) = 0.03535485 × Gamma_ERA40(m) + 1.41001133
T_site(m) = T_grid(m) + 0.07709488 − L_S25(m) × (site_elev_m − grid_elev_m) / 1000
```

参数来自 S25 的 MAT、WMMT、CMMT 联合标定。这个有效递减率吸收了 WorldClim 与样品网格高程差异、站点海拔误差和原始流程的像元选择影响。自由大气递减率可作为高海拔敏感性分析的另一套输入。

## 2. 输入 CSV

必须有以下字段。

```text
sample,site_elev_m,grid_elev_m,tgrid_01,...,tgrid_12,gamma_01,...,gamma_12
```

其中 `tgrid_01` 到 `tgrid_12` 是网格月平均温度，单位是 °C。`gamma_01` 到 `gamma_12` 是对应位置的 ERA-40 月递减率，单位是 K/km。`sample` 可以省略，省略时程序会自动生成行号名称。`gamma` 列可以留空，程序会使用 4.5 K/km 的默认值，但高海拔样品应尽量补齐本地 ERA-40 值。

仓库内提供了 `example_input.csv`。

## 3. 运行方式

在命令提示符中运行。

```bat
S25_Temperature_Lapse.exe --input example_input.csv --output result.csv
```

查看公式和分层依据。

```bat
S25_Temperature_Lapse.exe --describe
```

如果希望对高海拔样品直接使用本地 ERA-40 递减率，可以运行。

```bat
S25_Temperature_Lapse.exe --input example_input.csv --output result_high_safe.csv --strategy high-altitude-safe
```

## 4. 不同递减率的划分依据

当前方法本身是连续的月尺度公式，海拔边界用于质量控制和敏感性分析。所谓“不同递减率”来自两层信息。

第一层是每个月的本地气候差异。`Gamma_ERA40(m)` 随地点和月份变化，经过 S25 标定后得到 `L_S25(m)`。因此同一个样品的 12 个月递减率也可以不同。

第二层是高海拔的外推风险。当前 378 个 S25 样品的海拔 90% 分位数约为 1900 m，`>=2000 m` 有 37 个，`>=3000 m` 只有 6 个。程序将这些边界用于质量控制。

| 类别 | 海拔 | 默认处理 | 含义 |
|---|---:|---|---|
| `core` | `< 2000 m` | S25 连续经验式 | 位于样品分布的主体范围 |
| `high` | `2000–3000 m` | 可切换为本地 ERA-40 Gamma | 样品较少，属于稀疏外推区 |
| `very_high` | `>= 3000 m` | 建议本地 ERA-40 Gamma，并人工复核 | 当前 S25 中只有 6 个样品，样本量适合复核和敏感性分析 |

`2000 m` 和 `3000 m` 是基于现有 S25 样品分布的质量控制边界，代表样本密度变化的位置。有效样本按当前联合公式计算时，`core` 组 330 个样品的 MAT RMSE 为 0.360 °C，`high` 组 31 个样品的 MAT RMSE 为 0.463 °C，`very_high` 组 6 个样品的 MAT RMSE 为 0.337 °C。高海拔组样本少，误差估计会受单个样品影响，因此保留本地 ERA-40 Gamma 的敏感性模式。

默认 `latest` 模式对所有海拔使用同一个连续经验公式，并在输出中标记高海拔外推。`high-altitude-safe` 模式对 `high` 和 `very_high` 行直接使用本地 `Gamma_ERA40`，相当于采用当地月递减率，适合与 S25 经验结果并列检查。

如果高海拔样品没有提供 `gamma_01` 到 `gamma_12`，程序会显示警告并使用默认 4.5 K/km。正式计算应从同一套 ERA-40 网格提取本地月递减率后再运行。

## 5. 输出

输出包含校正后的 `corrected_01` 到 `corrected_12`，以及 `MAT`、`WMMT`、`CMMT`、`GROWSEAS`。同时保留 `s25_lapse_mean_k_per_km`、`local_era40_lapse_mean_k_per_km`、`selected_lapse_mean_k_per_km` 和 `rate_source`，便于审计每个样品实际用了哪一种递减率。

## 6. 适用边界

这个 EXE 负责温度递减和温度汇总。完整 CLAMP 11 变量链仍需要仓库中 `work/audit` 下的脚本、WorldClim 栅格和 ERA-40 数据。EXE 的输入应来自同一套网格提取规则，并统一分辨率和高程基准。

