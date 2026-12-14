# -*- coding: utf-8 -*-
"""Verify the Excel round trip keeps the Chinese headers (ASCII output only)."""
import os
from openpyxl import load_workbook

HERE = os.path.dirname(os.path.abspath(__file__))
xls = os.path.join(HERE, "..", "..", "outputs", "clamp_hainan", "S25复刻_预测vs实测.xlsx")
wb = load_workbook(xls, read_only=True)
ws = wb["per_station"]
hdr = [c.value for c in next(ws.iter_rows(min_row=1, max_row=1))]
expected = ["idx", "S25 名称", "对应站点", "lat", "lon", "海拔 m", "valid"]
print("header ok:", hdr[:7] == expected)
print("codepoints:", [[hex(ord(ch)) for ch in (v or "")] for v in hdr[1:7]])
print("sheet rows:", {n: (wb[n].max_row, wb[n].max_column) for n in wb.sheetnames})
wb.close()
