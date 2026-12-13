# -*- coding: utf-8 -*-
import math, openpyxl

wb = openpyxl.load_workbook('outputs/clamp_hainan/海南样点_CLAMP复算.xlsx', data_only=False)
ws = wb['逐月计算']
sites = ['Hainan 1','Hainan 2','Hainan 3','Hainan 4','Hainan 5','Mangrove']
ref = wb['参考数据']

def monthly(site_idx):
    r0 = 7 + 12*site_idx
    out = []
    for m in range(12):
        r = r0 + m
        D = ws.cell(row=r, column=4).value   # 样点海拔
        E = ws.cell(row=r, column=5).value   # 格点海拔
        F = ws.cell(row=r, column=6).value   # Tavg
        H = ws.cell(row=r, column=8).value   # Vapr kPa
        I = ws.cell(row=r, column=9).value   # Gamma
        R = ws.cell(row=r, column=18).value  # Pe
        S = ws.cell(row=r, column=19).value  # He
        K = F - I*(D-E)/1000.0               # corrected T
        es = 6.112*math.exp(17.67*K/(K+243.5))
        e = min(10.0*H, es)
        P = R*math.exp(-9.80665*(D-S)/(287.05*(K+273.15+I*(D-S)/2000.0)))
        SH = 622.0*e/(P-0.378*e)
        out.append((K, SH))
    return out

def solve(A, b):
    n = len(A)
    M = [row[:] + [b[i]] for i, row in enumerate(A)]
    for c in range(n):
        p = max(range(c, n), key=lambda r: abs(M[r][c]))
        M[c], M[p] = M[p], M[c]
        piv = M[c][c]
        for r in range(n):
            if r != c and abs(piv) > 1e-15:
                f = M[r][c]/piv
                for k in range(c, n+1):
                    M[r][k] -= f*M[c][k]
    return [M[i][n]/M[i][i] for i in range(n)]

def lstsq(feats, y):
    n = len(feats[0])
    A = [[sum(f[i]*f[j] for f in feats) for j in range(n)] for i in range(n)]
    b = [sum(f[i]*yy for f, yy in zip(feats, y)) for i in range(n)]
    return solve(A, b)

print(f"{'site':10} {'MATcorr':>9} {'SHann':>7} {'V1_book':>8} {'V2_dry':>8} {'V3forestK':>10} {'V4Kdry':>8} {'statENT':>8} {'hiRES':>8}")
results = []
for i, s in enumerate(sites):
    d = monthly(i)
    Tcorr = [x[0] for x in d]; SH = [x[1] for x in d]
    Tc = sum(Tcorr)/12; SHa = sum(SH)/12
    V1 = sum(1.004*t + 2.501*q + 0.000842*t*q for t, q in zip(Tcorr, SH))/12
    V2 = sum(1.004*t + 2.501*q + 0.00186*t*q for t, q in zip(Tcorr, SH))/12
    cpd, cw, cpv, L0 = 1.005, 4.19, 1.86, 2501.0
    V3 = sum((cpd*(1-q/1000)+cw*q/1000)*(t+273.15) + (L0+((t+273.15)-273.0)*(cpv-cw))*q/1000 for t, q in zip(Tcorr, SH))/12
    V4 = sum(1.004*(t+273.15) + 2.501*q for t, q in zip(Tcorr, SH))/12
    statE = ref.cell(row=7+i, column=17).value
    hiE = ref.cell(row=17+i, column=17).value
    results.append((s, Tc, SHa, V1, V2, V3, V4, statE, hiE))
    print(f"{s:10} {Tc:9.3f} {SHa:7.3f} {V1:8.2f} {V2:8.2f} {V3:10.2f} {V4:8.2f} {statE!s:>8} {hiE!s:>8}")

rows = []
for i in range(5):
    rows.append((ref.cell(row=7+i,column=7).value, ref.cell(row=7+i,column=8).value,
                 ref.cell(row=7+i,column=9).value, ref.cell(row=7+i,column=15).value,
                 ref.cell(row=7+i,column=16).value, ref.cell(row=7+i,column=17).value))
feats = [[MAT, SH, MAT*SH, 1.0] for MAT, W, C, RH, SH, EN in rows]
y = [EN for *_, EN in rows]
coef = lstsq(feats, y)
print('\nfit station ENTHAL = a*MAT + b*SH + c*MAT*SH + d:  a=%.4f b=%.4f c=%.5f d=%.4f' % tuple(coef))
for (MAT, W, C, RH, SH, EN), f in zip(rows, feats):
    pred = sum(c_*v for c_, v in zip(coef, f))
    print(f'  MAT={MAT:.4f} WMMT={W:.4f} CMMT={C:.4f} RH={RH:.2f} SH={SH:.4f} EN={EN:.4f} pred={pred:.4f} diff={EN-pred:+.4f}')

feats2 = []; y2 = []
for i in range(6):
    MAT = ref.cell(row=17+i,column=7).value; SH = ref.cell(row=17+i,column=16).value; EN = ref.cell(row=17+i,column=17).value
    TK = MAT + 273.15
    feats2.append([TK, SH, TK*SH, 1.0]); y2.append(EN)
coef2 = lstsq(feats2, y2)
print('\nfit HiRes ENTHAL = a*TK + b*SH + c*TK*SH + d:  a=%.6f b=%.4f c=%.6f d=%.4f' % tuple(coef2))
for i in range(6):
    MAT = ref.cell(row=17+i,column=7).value; SH = ref.cell(row=17+i,column=16).value; EN = ref.cell(row=17+i,column=17).value
    TK = MAT + 273.15
    pred = coef2[0]*TK + coef2[1]*SH + coef2[2]*TK*SH + coef2[3]
    print(f'  MAT={MAT:.3f} SH={SH:.4f} EN={EN:.3f} pred={pred:.3f} diff={EN-pred:+.3f}')

print('\nstation ENTHAL residuals:')
for MAT, W, C, RH, SH, EN in rows:
    print(f'  MAT={MAT:.3f} EN-2.501*SH={EN-2.501*SH:+.4f}  EN-(1.004*MAT+2.501*SH)={EN-(1.004*MAT+2.501*SH):+.4f}')
