# -*- coding: utf-8 -*-
"""重读修补后的工作簿，确认公式文本正确落盘。"""
import openpyxl, os

for f in [r"outputs/clamp_hainan/海南样点_CLAMP复算.xlsx",
          r"outputs/clamp_hainan/海南样点_CLAMP复算_20261203.xlsx"]:
    print("=" * 70)
    print(f, "存在:", os.path.exists(f))
    wb = openpyxl.load_workbook(f)
    print("sheets:", wb.sheetnames)

    ws = wb["逐月计算"]
    print("[逐月计算] O6 表头:", repr(ws["P6"].value if False else ws.cell(row=6, column=16).value))
    print("[逐月计算] P7 公式:", ws["P7"].value)
    print("[逐月计算] P78 公式:", ws["P78"].value)

    ws2 = wb["试算对照"]
    print("[试算对照] R6 表头:", ws2.cell(row=6, column=18).value)
    print("[试算对照] R7 公式:", ws2["R7"].value)
    print("[试算对照] R12 公式:", ws2["R12"].value)

    ws3 = wb["参考数据"]
    print("[参考数据] R6/S6/T6 表头:", [ws3.cell(row=6, column=c).value for c in (18, 19, 20)])
    print("[参考数据] R7 公式:", ws3["R7"].value)
    print("[参考数据] S7 公式:", ws3["S7"].value)

    ws4 = wb["口径与来源"]
    # 找湿焓行
    for r in range(1, 30):
        a = ws4.cell(row=r, column=1).value
        if a and ("焓" in str(a)):
            print(f"[口径与来源] A{r}:", a, "| B:", ws4.cell(row=r, column=2).value)
    print("[口径与来源] C17:", ws4["C17"].value)
    wb.close()
