# -*- coding: utf-8 -*-
import csv, openpyxl

def H2(T, S):
    return 274.72806 + 1.000483*T + 3.674194*S + 0.00348357*T*S

for f, lab in [('work/audit/data/WorldClim2_GRIDMet_3brAZ_11var.csv','WorldClim2'),
               ('work/audit/data/CRU2160_GRIDMet_3brAZ_11var.csv','CRU2160')]:
    rows = list(csv.DictReader(open(f, encoding='utf-8-sig')))
    cols = list(rows[0].keys())
    mcol = [c for c in cols if c.strip().upper().startswith('MAT')][0]
    scol = [c for c in cols if c.strip().upper().startswith('SH')][0]
    ecol = [c for c in cols if 'ENTH' in c.upper()][0]
    ds = []
    for r in rows:
        try:
            T=float(r[mcol]); S=float(r[scol]); E=float(r[ecol])
        except Exception:
            continue
        ds.append(E - H2(T,S)/10.0)
    n=len(ds)
    print(f'{lab}: n={n}  ENTHAL-H2/10: bias={sum(ds)/n:+.4f}  max|d|={max(abs(x) for x in ds):.4f}')

wb = openpyxl.load_workbook('outputs/clamp_hainan/海南样点_CLAMP复算.xlsx')
ref = wb['参考数据']
print('\n气象站表（行错位，数据实为下一号样点）:')
for i in range(5):
    MAT=ref.cell(row=7+i,column=7).value; SH=ref.cell(row=7+i,column=16).value; EN=ref.cell(row=7+i,column=17).value
    print(f'  行{i+1}: EN={EN:.4f}  H2/10={H2(MAT,SH)/10:.4f}  差={EN-H2(MAT,SH)/10:+.4f}')
print('更正表 HiRes（尺度×1，即未除10）:')
for i in range(6):
    MAT=ref.cell(row=17+i,column=7).value; SH=ref.cell(row=17+i,column=16).value; EN=ref.cell(row=17+i,column=17).value
    print(f'  plants行: EN={EN:.3f}  H2={H2(MAT,SH):.3f}  差={EN-H2(MAT,SH):+.3f}')
