# -*- coding: utf-8 -*-
import sys, re
sys.path.insert(0, r"work/pyshim")
import docx
d = docx.Document(r"outputs/clamp_hainan/海南样点_CLAMP气候参数计算详解.docx")
ps = d.paragraphs
checks = {
 52: "0 K 为基准",
 53: "q = SH / 1000",
 54: "321.45251",
 55: "月 H 求年平均",
 56: "24.010856",
 79: "口径已定案",
 80: "H2 / 10",
 81: "34.5740–35.7426",
 83: "2026-12-08 定稿",
 85: "max|d| ≤ 0.012",
 86: "342.3881",
 87: "35.74",
 88: "ΔZ",
 92: "H2 漏除 10",
}
ok = True
for i, key in checks.items():
    t = ps[i].text
    hit = key in t
    ok &= hit
    print(f"P{i}: {'OK ' if hit else 'MISS'} [{key}] {t[:70]}")
# 残留旧表述检查
bad = []
for i, p in enumerate(ps):
    for k in ["0 °C 为基准", "55.7581", "35.75 kJ", "无法由任何标准湿焓定义复现", "口径均无法从现有材料还原", "6–9 kJ/kg"]:
        if k in p.text:
            bad.append((i, k))
print("残留旧表述:", bad if bad else "无")
t5, t6, t8 = d.tables[5], d.tables[6], d.tables[8]
print("表6表头:", repr(t5.rows[0].cells[7].text))
print("表6首末:", t5.rows[1].cells[7].text, t5.rows[12].cells[7].text)
print("表7 ENTHAL:", t6.rows[11].cells[1].text[:50], "|", t6.rows[11].cells[2].text)
print("表9 ENTHAL 列:", [t8.rows[i].cells[5].text for i in range(1,7)])
print("ALL OK" if ok and not bad else "SOME CHECKS FAILED")
