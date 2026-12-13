# -*- coding: utf-8 -*-
import openpyxl
wb = openpyxl.load_workbook(r"outputs/clamp_hainan/海南样点_CLAMP复算.xlsx")
ws = wb["口径与来源"]
print("dims:", ws.dimensions, "max_row:", ws.max_row, "max_col:", ws.max_column)
for r in range(1, min(ws.max_row, 40) + 1):
    row_vals = []
    for c in range(1, min(ws.max_column, 6) + 1):
        v = ws.cell(row=r, column=c).value
        if v is not None:
            row_vals.append(f"{openpyxl.utils.get_column_letter(c)}{r}={str(v)[:120]}")
    if row_vals:
        print(" | ".join(row_vals))
wb.close()
