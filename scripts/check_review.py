"""Run from the repository root. Verify review accounting without licensed inputs."""
from pathlib import Path
from collections import Counter
import csv, json
base=Path('data/processed')
def rows(f): 
    with open(f,encoding='utf-8',newline='') as h: return list(csv.DictReader(h))
def keyed(f):
    data=rows(f)
    out={r['rid']:r for r in data}
    assert len(data)==len(out), f
    return out
x=keyed(base/'final_screen.csv')
y=keyed(base/'coded_studies.csv')
s=keyed('tables/secondary_studies.csv')
v=keyed(base/'manual_validation_labels.csv')
ft=keyed(base/'fulltext_audit.csv')
z=json.loads((base/'prisma_stage1.json').read_text())
assert sum(int(k['total']) for k in rows(base/'raw_counts.csv'))==z['raw']==7972
assert z['raw']-z['nonpaper']-z['dups']==z['unique']==4401
assert z['unique']-len(x)==1796
assert Counter(r['decision'] for r in x.values())==dict(include=677,secondary=34,exclude=1892,grey=2)
assert Counter(r['decided_by'] for r in x.values())==dict(rule=2315,reader=290)
assert set(y)=={i for i in x if x[i]['decision']=='include'}
assert len(s)==157 and len(set(s)-set(x))==121 and not set(y)&set(s)
assert set(keyed(base/'id_registry.csv'))==set(x)|set(s)
assert Counter(r['stream'].split('.')[0] for r in y.values())=={'A':457,'B':156,'A+B':19,'C':37,'D':8}
assert [i for i in y if int(y[i]['year'])>2026]==['R3071']
assert len(ft)==100 and set(ft)<=set(y)
learn={i for i in ft if ft[i]['learning']=='1'}
assert len(learn)==50
for r in rows('tables/fulltext_audit_adjudicated.csv'):
    hits={k for k in learn if ft[k][r['practice']]=='1'}
    confirmed=set(filter(None,r['studies'].split(';')))
    assert confirmed<=hits and len(hits)==int(r['automatic_hits']) and len(confirmed)==int(r['confirmed'])
assert len(v)==40 and sum(y[i]['stream'].split('.')[0]==a['stream'] for i,a in v.items())==37
keys='AST CFG DFG CALL CROSS TX GNN LLM SEQ ML STATIC FUZZ REENT PHISH PONZI'.split()
table=rows('tables/coding_validation.csv')
assert len(table)==len(keys)
tot=[0,0,0]
for key,t in zip(keys,table):
    ref={i for i in v if v[i][key]=='1'}
    pred={i for i in v if y[i][t['code']]=='1'}
    counts=[len(ref & pred),len(pred),len(ref)]
    assert counts==[int(t[k]) for k in ('TP','pred','positives')],key
    tot=[a+b for a,b in zip(tot,counts)]
assert tot==[102,112,112]
print('Review checks passed. Primary studies: 677. Related reviews: 157.')
print('Dictionary check: 102/112 precision and recall. Stream matches: 37/40.')
