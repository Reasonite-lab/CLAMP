# -*- coding: utf-8 -*-
import sys, re
sys.path.insert(0, r"work/pyshim")
import docx
d = docx.Document(r"outputs/clamp_hainan/海南样点_CLAMP气候参数计算详解.docx")
keys = ["H₀", "0 °C", "0°C", "55.75", "669.09", "35.75", "34.57", "53–63", "330–345", "350.52", "6–9", "38.9068", "焓"]
for i, p in enumerate(d.paragraphs):
    t = p.text
    hits = [k for k in keys if k in t]
    if hits:
        print(f"P{i} [{p.style.name}] hits={hits}")
        print("   ", t[:300].replace("\n", " / "))
# 表格单元格
for ti, t in enumerate(d.tables):
    for ri, row in enumerate(t.rows):
        for ci, c in enumerate(row.cells):
            ct = c.text
            hits = [k for k in keys if k in ct]
            if hits:
                print(f"T{ti} R{ri}C{ci} hits={hits}: {ct[:120]!r}")
