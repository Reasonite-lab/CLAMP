# -*- coding: utf-8 -*-
import sys
sys.path.insert(0, r"work/pyshim")
import docx
d = docx.Document(r"outputs/clamp_hainan/海南样点_CLAMP气候参数计算详解.docx")
ps = d.paragraphs
for i in [52,53,54,55,56,57,79,80,81,84,85,86,87,88,92]:
    print(f"--- P{i} [{ps[i].style.name}] ---")
    print(ps[i].text)
    print()
for ti, name in [(5,"表6"),(6,"表7"),(8,"表9")]:
    t = d.tables[ti]
    print(f"===== {name} ({len(t.rows)}x{len(t.columns)}) =====")
    for r in t.rows:
        print(" | ".join(c.text for c in r.cells))
    print()
