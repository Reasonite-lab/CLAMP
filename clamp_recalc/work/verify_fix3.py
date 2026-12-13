# -*- coding: utf-8 -*-
import openpyxl
for f in [r"outputs/clamp_hainan/海南样点_CLAMP复算.xlsx",
          r"outputs/clamp_hainan/海南样点_CLAMP复算_20261203.xlsx"]:
    wb = openpyxl.load_workbook(f)
    ws = wb["口径与来源"]
    print("=" * 30, f.split("\\")[-1])
    print("B15:", ws["B15"].value)
    print("C15:", ws["C15"].value)
    wb.close()
