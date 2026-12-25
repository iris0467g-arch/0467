"""Recheck stored decisions and optimize the same problem in the opposite direction."""
from pathlib import Path
import csv,json
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter
p=Path(__file__).resolve().parent
o=p/'selection_224'
def read(path):
    with open(path) as f:return list(csv.DictReader(f))
rows=read(p/'dev_scores.csv')
summary=read(o/'summary.csv')
meta=json.loads((o/'sources.json').read_text())
label=np.array([r['label'] for r in rows])
att=np.array([r['attack'] for r in rows])
t=label=='target';n=label=='nontarget';k=(label=='spoof')&(att!='A06')
rates=[]
for method,info in meta['runs'].items():
    raw=read(o/(method+'.csv'))
    lut={a['id']:float(a['real_score']) for a in raw}
    c=np.array([lut[r['audio']] for r in rows])
    for cut in json.loads((o/'thresholds.json').read_text()):
        if cut['model']!=method:continue
        temp=cut['template']
        s=np.array([a[temp] for a in rows],np.float32)
        row=next(r for r in summary if r['model']==method and r['template']==temp and r['rule']=='matched')
        y=(s>=cut['sv_ge'])&(c>=cut['cm_cut'])
        budget=int(row['target_errors'])
        assert (~y&t).sum()==budget and (y&n).sum()==int(row['nontarget_errors'])
        for i in range(1,7):
            assert (y&(att==f'A0{i}')).sum()==int(row[f'A0{i}_errors'])
        # Reverse the search: fix CM, derive the strongest feasible ASV threshold.
        costs=[]
        for cm in np.sort(c[t])[:budget+1]:
            sv=np.sort(s[t&(c>=cm)])[budget-(t&(c<cm)).sum()]
            a=(s>=sv)&(c>=cm)
            if (t&~a).sum()==budget:costs.append((a&n).sum()*k.sum()+(a&k).sum()*n.sum())
        assert min(costs)==(y&n).sum()*k.sum()+(y&k).sum()*n.sum()
        rates.append([temp,method,budget,(y&n).sum(),(y&k).sum(),(y&(att=='A06')).sum()])
print('Frozen decisions and reversed search verified',rates)
