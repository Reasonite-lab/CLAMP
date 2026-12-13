# -*- coding: utf-8 -*-
import openpyxl, csv

# 1) 全精度逐月 H（站点105）
print("== enthalpy_hainan_monthly.csv site 105 ==")
with open(r"work/audit/out/enthalpy_hainan_monthly.csv", encoding="utf-8-sig") as f:
    for row in csv.DictReader(f):
        if row["site"] == "105":
            print(f"月{row['month']}: T={float(row['T']):.6f} SH={float(row['SH']):.6f} H={float(row['H']):.4f}")

# 2) 参考数据表 G/P/Q 列内容
wb = openpyxl.load_workbook(r"outputs/clamp_hainan/海南样点_CLAMP复算.xlsx")
ws = wb["参考数据"]
from openpyxl.utils import get_column_letter
print("\n== 参考数据 表头 row6 ==")
print([ws.cell(row=6, column=c).value for c in range(1, 21)])
print("\n== 参考数据 rows 7-11 (B,G,P,Q) ==")
for r in range(7, 12):
    print(r, ws.cell(row=r, column=2).value, "| G:", ws.cell(row=r, column=7).value,
          "| P:", ws.cell(row=r, column=16).value, "| Q:", ws.cell(row=r, column=17).value)
wb.close()
