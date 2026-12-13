# -*- coding: utf-8 -*-
import sys, re
sys.path.insert(0, r"work/pyshim")
import docx
d = docx.Document(r"outputs/clamp_hainan/海南样点_CLAMP气候参数计算详解.docx")
ps = d.paragraphs
for i in [53, 54, 80]:
    xml = ps[i]._p.xml
    # 提取 m:t 文本（公式内的文本节点）
    texts = re.findall(r'<m:t[^>]*>([^<]*)</m:t>', xml)
    print(f"P{i} math texts:", texts)
    print(f"P{i} full OMML present:", '<m:oMath' in xml)
    print()
# 表8 (T7) 内容
t = d.tables[7]
print("===== 表8 =====")
for r in t.rows:
    print(" | ".join(c.text for c in r.cells))
