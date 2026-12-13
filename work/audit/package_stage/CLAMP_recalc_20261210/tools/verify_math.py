# -*- coding: utf-8 -*-
import sys
sys.path.insert(0, r"work/pyshim")
import docx
d = docx.Document(r"outputs/clamp_hainan/海南样点_CLAMP气候参数计算详解.docx")
M = '{http://schemas.openxmlformats.org/officeDocument/2006/math}t'
for i in [53, 54, 80]:
    ts = d.paragraphs[i]._p.findall('.//' + M)
    print(f"P{i} m:t:", [t.text for t in ts])
