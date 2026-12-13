# -*- coding: utf-8 -*-
import math, openpyxl

print('=== 1. 插值权重复核 ===')
lat, lon = 18.742, 108.838
res = 30/3600.0
latN = math.ceil(lat/res)*res - res/2
lonW = math.floor(lon/res)*res + res/2
u = (lon - lonW)/res; v = (latN - lat)/res
w = [(1-u)*(1-v), u*(1-v), (1-u)*v, u*v]
print(f'WorldClim: u={u:.6f} v={v:.6f} weights={[round(x,8) for x in w]} sum={sum(w):.10f}')
print('  文档表1: u=0.06 v=0.46, w=0.5076/0.0324/0.4324/0.0276, 降水=23.9076')
prec = 0.5076*24 + 0.0324*22 + 0.4324*24 + 0.0276*23
print(f'  复算降水={prec:.4f}')

u2 = (lon-107.5)/2.5; v2 = (20.0-lat)/2.5
w2 = [(1-u2)*(1-v2), u2*(1-v2), (1-u2)*v2, u2*v2]
print(f'ERA40 2.5°: u={u2:.6f} v={v2:.6f} weights={[round(x,8) for x in w2]} sum={sum(w2):.10f}')
print('  文档表3: 0.23091264/0.26588736/0.23388736/0.26931264')

latA, latB = 18.910357, 17.509591
lonA, lonB = 108.28125, 109.68750
u3 = (lon-lonA)/(lonB-lonA); v3 = (latA-lat)/(latA-latB)
w3 = [(1-u3)*(1-v3), u3*(1-v3), (1-u3)*v3, u3*v3]
print(f'ERA40 高斯: u={u3:.6f} v={v3:.6f} weights={[round(x,8) for x in w3]} sum={sum(w3):.10f}')
print('  文档表4: 0.53148382/0.34832680/0.07260507/0.04758431')

print()
print('=== 2. 三套数据站点配对交叉比对 ===')
wb = openpyxl.load_workbook('outputs/clamp_hainan/海南样点_CLAMP复算.xlsx', data_only=False)
ref = wb['参考数据']; ws = wb['逐月计算']

def recalc(site):
    r0 = 7 + 12*site
    Ts, SHs, Ps, Vap = [], [], [], []
    for m in range(12):
        r = r0+m
        D = ws.cell(row=r,column=4).value; E = ws.cell(row=r,column=5).value
        F = ws.cell(row=r,column=6).value; H = ws.cell(row=r,column=8).value
        I = ws.cell(row=r,column=9).value; R = ws.cell(row=r,column=18).value
        S = ws.cell(row=r,column=19).value; G = ws.cell(row=r,column=7).value
        K = F - I*(D-E)/1000.0
        es = 6.112*math.exp(17.67*K/(K+243.5)); e = min(10*H, es)
        P = R*math.exp(-9.80665*(D-S)/(287.05*(K+273.15+I*(D-S)/2000.0)))
        SH = 622.0*e/(P-0.378*e)
        Ts.append(K); SHs.append(SH); Ps.append(G); Vap.append(H)
    w3 = [(Ps[m]+Ps[(m+1)%12]+Ps[(m+2)%12])/10.0 for m in range(12)]
    RHm = []
    for t, hv in zip(Ts, Vap):
        es = 6.112*math.exp(17.67*t/(t+243.5))
        RHm.append(100*min(10*hv, es)/es)
    out = {}
    out['MAT'] = sum(Ts)/12; out['WMMT'] = max(Ts); out['CMMT'] = min(Ts)
    out['GSP'] = sum(p for t,p in zip(Ts,Ps) if t>=10)/10
    out['WET'] = max(w3); out['DRY'] = min(w3)
    out['RH'] = sum(RHm)/12; out['SH'] = sum(SHs)/12
    return out

rec = [recalc(i) for i in range(6)]
cols = {'MAT':7,'WMMT':8,'CMMT':9,'GSP':11,'WET':13,'DRY':14,'RH':15,'SH':16}
for k in cols:
    rv = [round(rec[i][k],2) for i in range(5)]
    sv = [ref.cell(row=7+i,column=cols[k]).value for i in range(5)]
    hv = [ref.cell(row=17+i,column=cols[k]).value for i in range(5)]
    sv = [round(v,2) if isinstance(v,(int,float)) else v for v in sv]
    hv = [round(v,2) if isinstance(v,(int,float)) else v for v in hv]
    print(f'{k:5} 复算1-5: {rv}')
    print(f'      站表1-5: {sv}')
    print(f'      HiRes:   {hv}')

print()
print('=== 3. 气象站表每行与哪一号样点最接近（HiRes / 复算） ===')
for k in ['MAT','CMMT','GSP','WET','DRY','SH','RH']:
    print(f'-- {k} --')
    for i in range(5):
        sv = ref.cell(row=7+i,column=cols[k]).value
        if not isinstance(sv,(int,float)): continue
        dh = sorted((abs(sv-ref.cell(row=17+j,column=cols[k]).value), j+1) for j in range(6)
                    if isinstance(ref.cell(row=17+j,column=cols[k]).value,(int,float)))
        dr = sorted((abs(sv-rec[j][k]), j+1) for j in range(5))
        print(f'  站表第{i+1}行={sv:>10.3f}  最近HiRes=No.{dh[0][1]}(Δ{dh[0][0]:.3f})  最近复算=No.{dr[0][1]}(Δ{dr[0][0]:.3f})  其次HiRes=No.{dh[1][1]}(Δ{dh[1][0]:.3f})')
