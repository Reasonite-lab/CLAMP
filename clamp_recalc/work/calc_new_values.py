# -*- coding: utf-8 -*-
"""计算 docx 重写所需的新数值。"""
import openpyxl

def H2(T, S):
    return 274.72806 + 1.000483*T + 3.674194*S + 0.00348357*T*S

def month_H(T, SH):  # K 基准 Forest 月式, SH g/kg
    q = SH / 1000.0
    return (1.004*(1-q) + 4.19*q)*(T + 273.15) + (2501 - 2.33*T)*q

wb = openpyxl.load_workbook(r"outputs/clamp_hainan/海南样点_CLAMP复算.xlsx")

ws = wb["逐月计算"]
print("== 站点1 逐月 K 基准月 H ==")
Ts, SHs = [], []
for r in range(7, 19):
    T = ws.cell(row=r, column=11).value   # K 列
    SH = ws.cell(row=r, column=15).value  # O 列
    Ts.append(T); SHs.append(SH)
    H = month_H(T, SH)
    q = SH/1000.0
    t1 = (1.004*(1-q)+4.19*q)*(T+273.15)
    t2 = (2501-2.33*T)*q
    print(f"月{r-6}: T={T:.6f} SH={SH:.6f} -> H={H:.4f}  (项1={t1:.5f}, 项2={t2:.5f})")
print("年均(K基准月H平均):", sum(month_H(T,S) for T,S in zip(Ts,SHs))/12)

ws2 = wb["试算对照"]
print("\n== 六站 H2/10 ==")
for r in range(7, 13):
    no = ws2.cell(row=r, column=3).value
    MAT = ws2.cell(row=r, column=8).value
    SH = ws2.cell(row=r, column=17).value
    print(f"{no}: MAT={MAT}, SH={SH} -> H2/10={H2(MAT,SH)/10:.4f}")

print("\n== 站点1 年值 H2/10 ==")
MAT1 = ws2.cell(row=7, column=8).value; SH1 = ws2.cell(row=7, column=17).value
print(f"MAT={MAT1}, SH={SH1}, H2/10={H2(MAT1,SH1)/10:.4f}")

ws3 = wb["参考数据"]
print("\n== 参考数据五行核对 ==")
for r in range(7, 12):
    name = ws3.cell(row=r, column=2).value
    MAT = ws3.cell(row=r, column=7).value   # G
    SH = ws3.cell(row=r, column=16).value   # P
    EN = ws3.cell(row=r, column=17).value   # Q
    h = H2(MAT, SH)/10
    print(f"{name}: MAT={MAT} SH={SH} EN={EN} H2/10={h:.4f} diff={EN-h:+.4f}")
wb.close()
