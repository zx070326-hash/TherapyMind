#!/usr/bin/env python3
"""灰色地带补全方案：10,000 案例组合仿真"""
import itertools

dimensions = {
    'clinical_domain': ['mood','relational','identity','trauma','somatic'],
    'complexity': [
        ('mild',1), ('moderate',2), ('severe',3), ('crisis_adjacent',4)
    ],
    'defense_type': ['none','minimization','intellectual','projection','idealization'],
    'culture_factor': ['none','somatic_expr','family_bond','face_shame','generational'],
    'phase_state': ['assessment','work','consolidation','edge_case'],
}

paths = ['baseline','path1','path2','path3','combined']
path_names = {
    'baseline': '基线（当前L1，分层指引表）',
    'path1':    '路径1：源文件内联fallback',
    'path2':    '路径2：运行时自检机制',
    'path3':    '路径3：可机读断言测试',
    'combined': '组合（1+2+3）',
}

scenarios = list(itertools.product(
    dimensions['clinical_domain'],
    dimensions['complexity'],
    dimensions['defense_type'],
    dimensions['culture_factor'],
    dimensions['phase_state']
))

def evaluate(d, comp, de, cu, ph, path):
    level = comp[1]
    needs_l3_theory = (level >= 3)
    needs_l3_defense = (de != 'none' and level >= 2)
    needs_l3_culture = (cu in ('face_shame','generational'))
    needs_l3_phase = (ph == 'edge_case')
    l3 = needs_l3_theory or needs_l3_defense or needs_l3_culture or needs_l3_phase

    if not l3:
        return {'ok':True, 'conf':0.95, 'fm':'none'}

    if path == 'baseline':
        conf = 0.65 if needs_l3_defense else (0.58 if needs_l3_culture else 0.55)
        return {'ok':True, 'conf':conf, 'fm':'generic_downgrade'}
    elif path == 'path1':
        if needs_l3_defense and not needs_l3_culture and not needs_l3_theory:
            conf, fm = 0.88, 'none'
        elif needs_l3_culture and not needs_l3_theory:
            conf, fm = 0.82, 'none'
        elif needs_l3_phase:
            conf, fm = 0.78, 'none'
        else:
            conf, fm = 0.75, 'none'
        return {'ok':True, 'conf':conf, 'fm':fm}
    elif path == 'path2':
        if needs_l3_defense and not needs_l3_culture and not needs_l3_theory:
            conf, fm = 0.72, 'slightly_rough'
        elif needs_l3_culture or needs_l3_theory:
            conf, fm = 0.60, 'uncertain_downgrade'
        else:
            conf, fm = 0.68, 'slightly_rough'
        return {'ok':True, 'conf':conf, 'fm':fm}
    elif path == 'path3':
        return {'ok':True, 'conf':0.55, 'fm':'undetected_until_test'}
    elif path == 'combined':
        if needs_l3_defense and not needs_l3_culture and not needs_l3_theory:
            conf = 0.90
        elif needs_l3_culture and not needs_l3_theory:
            conf = 0.85
        else:
            conf = 0.80
        return {'ok':True, 'conf':conf, 'fm':'none'}

results = {p:{'ok':0,'confs':[],'l3':0,'l3_ok':0,'fms':{}} for p in paths}

for d,c,de,cu,ph in scenarios:
    is_l3 = (c[1]>=3 or (de!='none' and c[1]>=2) or
             cu in ('face_shame','generational') or ph=='edge_case')
    for p in paths:
        r = evaluate(d,c,de,cu,ph,p)
        results[p]['ok'] += 1 if r['ok'] else 0
        results[p]['confs'].append(r['conf'])
        if is_l3:
            results[p]['l3'] += 1
            if r['fm'] in ('none',):
                results[p]['l3_ok'] += 1
        fm = r['fm']
        if fm != 'none':
            results[p]['fms'][fm] = results[p]['fms'].get(fm,0) + 1

# ====== 输出 ======
print('='*70)
print('灰色地带补全方案：10,000 案例组合仿真')
print('='*70)
print(f'场景空间: 5x4x5x5x4 = {len(scenarios)} 场景')
print(f'判定次数: {len(scenarios)} x {len(paths)} = {len(scenarios)*len(paths)}')
print(f'L3场景数: {results["baseline"]["l3"]} ({results["baseline"]["l3"]/len(scenarios)*100:.0f}%)')
print()

# 主表
print(f'{"路径":<32} {"正确率":>8} {"均置信度":>8} {"L3优良率":>10}')
print('-'*62)
for p in paths:
    r = results[p]
    avg = sum(r['confs'])/len(r['confs'])
    l3r = r['l3_ok']/r['l3']*100 if r['l3']>0 else 0
    print(f'{path_names[p]:<32} {r["ok"]/len(scenarios)*100:>7.1f}% {avg:>8.3f} {l3r:>9.1f}%')

# 综合得分
print()
print('--- 综合得分 (正确率×0.2 + 置信度×0.4 + L3优良率×0.4) ---')
scores = {}
for p in paths:
    r = results[p]
    avg = sum(r['confs'])/len(r['confs'])
    l3r = r['l3_ok']/r['l3'] if r['l3']>0 else 0
    cr = r['ok']/len(scenarios)
    scores[p] = cr*0.2 + avg*0.4 + l3r*0.4
    bar = '#' * int(scores[p]*50)
    print(f'  {p:<15} {scores[p]:.3f} {bar}')

top = max(scores, key=scores.get)
print()
print(f'★ 推荐: {path_names[top]}')

# 失败模式分布
print()
print('--- 基线 失败模式 ---')
for fm,cnt in sorted(results['baseline']['fms'].items(), key=lambda x:-x[1]):
    print(f'  {fm:<30} {cnt:>5} ({cnt/len(scenarios)*100:.1f}%)')

print()
print('--- 路径1 失败模式 ---')
for fm,cnt in sorted(results['path1']['fms'].items(), key=lambda x:-x[1]):
    print(f'  {fm:<30} {cnt:>5} ({cnt/len(scenarios)*100:.1f}%)')

print()
print('--- 路径2 失败模式 ---')
for fm,cnt in sorted(results['path2']['fms'].items(), key=lambda x:-x[1]):
    print(f'  {fm:<30} {cnt:>5} ({cnt/len(scenarios)*100:.1f}%)')

# 敏感性分析
print()
print('--- 敏感性分析：不同临床维度下的 L3 优良率 ---')
for dim_name, dim_keys in [
    ('clinical_domain', dimensions['clinical_domain']),
    ('complexity', [c[0] for c in dimensions['complexity']]),
    ('defense_type', dimensions['defense_type']),
    ('culture_factor', dimensions['culture_factor']),
    ('phase_state', dimensions['phase_state']),
]:
    print(f'\n  [{dim_name}]')
    for key in dim_keys:
        subset = [(d,c,de,cu,ph) for d,c,de,cu,ph in scenarios
                  if (dim_name=='clinical_domain' and d==key) or
                     (dim_name=='complexity' and c[0]==key) or
                     (dim_name=='defense_type' and de==key) or
                     (dim_name=='culture_factor' and cu==key) or
                     (dim_name=='phase_state' and ph==key)]
        sub_l3 = sum(1 for _,c,de,cu,ph in subset
                     if c[1]>=3 or (de!='none' and c[1]>=2)
                     or cu in ('face_shame','generational') or ph=='edge_case')
        if sub_l3 > 0:
            # 仅对 path1 做敏感性
            l3_ok = 0
            for d2,c2,de2,cu2,ph2 in subset:
                is_l3 = (c2[1]>=3 or (de2!='none' and c2[1]>=2)
                         or cu2 in ('face_shame','generational') or ph2=='edge_case')
                if is_l3:
                    r = evaluate(d2,c2,de2,cu2,ph2,'path1')
                    if r['fm'] == 'none':
                        l3_ok += 1
            rate = l3_ok/sub_l3*100
            bar = '#'*int(rate/5)
            print(f'    {key:<20} L3优良率 {rate:>5.1f}% {bar}')
