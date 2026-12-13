# -*- coding: utf-8 -*-
"""把湿焓口径改为官方 H2/10（逐月列为 K 基准 Forest 式），并同步参考数据核查。"""
import math, shutil, openpyxl

def monthly_k(K, SH):
    q = SH/1000.0
    return (1.004*(1-q)+4.19*q)*(K+273.15) + (2501-2.33*K)*q

def H2(T, S):
    return 274.72806 + 1.000483*T + 3.674194*S + 0.00348357*T*S

P_NEW = ('=IF(COUNT(O{r})=1,(1.004*(1-O{r}/1000)+4.19*O{r}/1000)*(K{r}+273.15)'
         '+(2501-2.33*K{r})*O{r}/1000,"")')
R_NEW = ('=IF(COUNT(H{r},Q{r})=2,(274.72806+1.000483*H{r}+3.674194*Q{r}'
         '+0.00348357*H{r}*Q{r})/10,"")')

for path in ['outputs/clamp_hainan/海南样点_CLAMP复算.xlsx',
             'outputs/clamp_hainan/海南样点_CLAMP复算_20261203.xlsx']:
    if '_20261203' in path:
        shutil.copyfile('outputs/clamp_hainan/海南样点_CLAMP复算.xlsx', path)
    wb = openpyxl.load_workbook(path)

    ws = wb['逐月计算']
    ws['P6'] = '月 H (K 基准, kJ/kg)'
    for r in list(range(7,19))+list(range(19,31))+list(range(31,43))+list(range(43,55))+list(range(55,67))+list(range(67,79)):
        ws.cell(row=r, column=16).value = P_NEW.format(r=r)

    w2 = wb['试算对照']
    w2['R6'] = 'ENTHAL (kJ/kg, H2/10)'
    for i in range(6):
        r = 7+i
        w2.cell(row=r, column=18).value = R_NEW.format(r=r)

    ref = wb['参考数据']
    ref['R6'] = 'H2/10 复现'
    ref['S6'] = 'EN − H2/10'
    ref['T6'] = '湿焓核对'
    for i in range(6):
        r = 7+i
        ref.cell(row=r, column=18).value = ('=IF(COUNT(G{r},P{r})=2,(274.72806+1.000483*G{r}'
            '+3.674194*P{r}+0.00348357*G{r}*P{r})/10,"")').format(r=r)
        ref.cell(row=r, column=19).value = '=IF(COUNT(Q{r},R{r})=2,Q{r}-R{r},"")'.format(r=r)
        ref.cell(row=r, column=20).value = ('=IF(COUNT(Q{r},R{r})=2,IF(ABS(S{r})<0.05,"口径已明，吻合",'
            '"偏差"),"缺参考值")').format(r=r)

    ks = wb['口径与来源']
    for row in ks.iter_rows():
        for c in row:
            if c.value == '湿焓':
                pass
    # 找“湿焓”行与 C17 说明
    for row in ks.iter_rows():
        for c in row:
            if isinstance(c.value, str):
                if c.value.startswith('月 H₀ ='):
                    c.value = ('湿焓口径（2026-12-08 定稿）：月列 H 为 K 基准 Forest 式 '
                        'H = [1.004(1−q)+4.19q](T+273.15) + (2501−2.33T)q，q=SH/1000；'
                        '年 ENTHAL 用官方 S25 口径 H2/10 = (274.72806+1.000483·MAT+3.674194·SH'
                        '+0.00348357·MAT·SH)/10（Yang 对 K 基准湿焓的全局拟合）。'
                        '官方 144 站校准文件与 H2/10 最大差 0.012 kJ/kg；'
                        '气象站表参考值即 H2/10（差<0.01），更正表 HiRes 为 H2（漏除 10，差<0.04）。')
                if c.value.startswith('气象站参考值与 HiResGRIDMet 原值均保留'):
                    c.value = ('气象站参考值与 HiResGRIDMet 原值均保留。2026-12-08 口径已定案：'
                        '官方 ENTHAL = H2/10（见上行），两套参考值均可精确复现——气象站表为 H2/10、'
                        '更正表为 H2 漏除 10。行序错位结论（第 7.2 节）不变。')

    wb.save(path)
    print('patched:', path)

# 输出新值供 docx 更新
wb = openpyxl.load_workbook('outputs/clamp_hainan/海南样点_CLAMP复算.xlsx')
ws = wb['逐月计算']
print('\n站点1 逐月新值 (K, SH, H月):')
for m in range(12):
    r = 7+m
    D=ws.cell(row=r,column=4).value; E=ws.cell(row=r,column=5).value
    F=ws.cell(row=r,column=6).value; H=ws.cell(row=r,column=8).value
    I=ws.cell(row=r,column=9).value; R=ws.cell(row=r,column=18).value
    S=ws.cell(row=r,column=19).value
    K = F - I*(D-E)/1000.0
    es = 6.112*math.exp(17.67*K/(K+243.5)); e = min(10*H, es)
    P_ = R*math.exp(-9.80665*(D-S)/(287.05*(K+273.15+I*(D-S)/2000.0)))
    SH = 622.0*e/(P_-0.378*e)
    print(f'  {m+1}: T={K:.6f} SH={SH:.6f} H={monthly_k(K,SH):.4f}')
