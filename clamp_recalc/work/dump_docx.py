# -*- coding: utf-8 -*-
"""dump 详解文档全部段落与表格，供定位修改点。"""
import sys
sys.path.insert(0, r"work/pyshim")
import docx
d = docx.Document(r"outputs/clamp_hainan/海南样点_CLAMP气候参数计算详解.docx")
# 建立 body 元素顺序: 段落与表格交错
from docx.table import Table
from docx.text.paragraph import Paragraph
body = d.element.body
ti = 0
pi = 0
items = []
for child in body.iterchildren():
    if child.tag.endswith('}p'):
        p = Paragraph(child, d)
        items.append(("P", pi, p.style.name, p.text))
        pi += 1
    elif child.tag.endswith('}tbl'):
        t = Table(child, d)
        items.append(("T", ti, f"{len(t.rows)}x{len(t.columns)}", ""))
        ti += 1
for kind, idx, meta, text in items:
    if kind == "P":
        print(f"P{idx} [{meta}] {text[:200]}")
    else:
        print(f"T{idx} [table {meta}]")
