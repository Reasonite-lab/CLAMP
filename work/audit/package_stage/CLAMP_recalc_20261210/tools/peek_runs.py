# -*- coding: utf-8 -*-
import sys
sys.path.insert(0, r"work/pyshim")
import docx
d = docx.Document(r"outputs/clamp_hainan/海南样点_CLAMP气候参数计算详解.docx")
for i in [55, 56, 79, 81, 84, 85, 86, 87, 88, 92]:
    p = d.paragraphs[i]
    print(f"P{i}: runs={len(p.runs)}")
    for j, r in enumerate(p.runs[:4]):
        print(f"   run{j}: bold={r.bold} text={r.text[:40]!r}")
# 表格单元格 run 结构（T5 表头、T6 ENTHAL 行）
t5 = d.tables[5]
c = t5.rows[0].cells[7]
print("T5 header cell runs:", [(r.bold, r.text) for p in c.paragraphs for r in p.runs])
c2 = t5.rows[1].cells[7]
print("T5 data cell runs:", [(r.bold, r.text) for p in c2.paragraphs for r in p.runs])
t6 = d.tables[6]
for ci in range(3):
    cc = t6.rows[11].cells[ci]
    print(f"T6 R11C{ci} paras={len(cc.paragraphs)} runs={[r.text for p in cc.paragraphs for r in p.runs]}")
t8 = d.tables[8]
c3 = t8.rows[1].cells[5]
print("T8 data cell runs:", [(r.bold, r.text) for p in c3.paragraphs for r in p.runs])
