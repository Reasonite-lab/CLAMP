# -*- coding: utf-8 -*-
import sys
sys.path.insert(0, r"work/pyshim")
import docx
d = docx.Document(r"outputs/clamp_hainan/海南样点_CLAMP气候参数计算详解.docx")
for i in [53, 54, 80]:
    xml = d.paragraphs[i]._p.xml
    print(f"===== P{i} (len={len(xml)}) =====")
    print(xml[:3500])
    print()
