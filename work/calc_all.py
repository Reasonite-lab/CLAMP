# -*- coding: utf-8 -*-
def H2(T, S):
    return 274.72806 + 1.000483*T + 3.674194*S + 0.00348357*T*S

def H_forest(T, SH):  # Forest 原式（月式用于年均 MAT/SH 的近似）
    q = SH/1000.0
    return (1.004*(1-q)+4.19*q)*(T+273.15) + (2501-2.33*T)*q

print("== 站点1 一月算例三项 ==")
T = 14.871586855773419; SH = 9.538702116380602
q = SH/1000.0
t1 = (1.004*(1-q)+4.19*q)*(T+273.15)
t2 = (2501-2.33*T)*q
print(f"T={T:.6f} SH={SH:.6f} q={q:.9f}")
print(f"项1=[1.004(1-q)+4.19q](T+273.15) = {t1:.5f}")
print(f"项2=(2501-2.33T)q = {t2:.5f}")
print(f"H = {t1+t2:.5f}")

print("\n== 六站年值 H2/10（复算 MAT/SH） ==")
sites = [("105",19.8446166981936,14.229475419237742),
         ("106",20.82078109783806,14.09683309362196),
         ("107",22.491811682849033,14.742223634329013),
         ("108",18.51009311695183,14.746658870415702),
         ("109",24.496556047223333,15.205613637138784),
         ("104",24.158302507439867,15.586478056929302)]
for no, m, s in sites:
    print(f"{no}: MAT={m:.4f} SH={s:.4f} H2/10={H2(m,s)/10:.4f}")

print("\n== HiRes 六行 Forest 原式 vs H2 ==")
hires = [("1",22.967,14.488,352.07),("2",22.765,14.133,350.52),("3",23.462,14.653,353.21),
         ("4",22.641,14.291,350.98),("5",24.362,15.361,356.82),("红树林",24.4129,15.9625,359.153)]
for nm, m, s, en in hires:
    hf = H_forest(m, s)
    print(f"HiRes{nm}: MAT={m} SH={s} Forest≈{hf:.1f} H2={H2(m,s):.3f} H2-Forest={H2(m,s)-hf:+.1f} EN-H2={en-H2(m,s):+.3f}")

print("\n== 站点1 年值 H2/10（表7用） ==")
m, s = sites[0][1], sites[0][2]
print(f"H2={H2(m,s):.4f}  H2/10={H2(m,s)/10:.4f}")

print("\n== 12 个月 H 合计与平均（核对表7旧数字） ==")
import csv
hs = []
with open(r"work/audit/out/enthalpy_hainan_monthly.csv", encoding="utf-8-sig") as f:
    for row in csv.DictReader(f):
        if row["site"] == "105":
            hs.append(float(row["H"]))
print(f"sum={sum(hs):.6f} mean={sum(hs)/12:.6f}")
