# -*- coding: utf-8 -*-
import openpyxl
wb = openpyxl.load_workbook(r"outputs/clamp_hainan/海南样点_CLAMP复算.xlsx")
ws = wb["逐月计算"]
from openpyxl.utils import get_column_letter
print("row6 headers:")
for c in range(1, 20):
    v = ws.cell(row=6, column=c).value
    print(f"  {get_column_letter(c)}6: {v!r}")
print("row7 values:")
for c in range(1, 20):
    v = ws.cell(row=7, column=c).value
    print(f"  {get_column_letter(c)}7: {str(v)[:60]!r}")
wb.close()
