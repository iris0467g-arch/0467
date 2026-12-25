"""Recheck stored decisions and optimize the same problem in the opposite direction."""
from pathlib import Path
import csv,json
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter
p=Path(__file__).resolve().parent
o=p/'joint_epoch5'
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
    raw=read(p.parent/'baseline_runs'/info['folder']/'dev_05.csv')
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
r=[v for v in summary if v['template']=='local' and v['rule']=='matched']
names=['完整基线','留出 A06','等量六类']
colors=['#194A72','#B5522B','#10756D']
plt.rcParams.update({'font.family':'Microsoft YaHei','font.size':11,'axes.spines.top':False,'axes.spines.right':False})
fig,axs=plt.subplots(1,3,figsize=(11.5,3.35),sharey=True,layout='constrained')
for ax,key,title in zip(axs,['A06','A01-A05','nontarget'],['A06','A01 至 A05 合并','其他真人']):
    vals=[float(v[key+'_pct']) for v in r]
    bars=ax.barh([2,1,0],vals,color=colors,height=.49)
    ax.bar_label(bars,labels=[f'{v:.2f}%' for v in vals],padding=4,fontsize=10)
    ax.set_yticks([2,1,0],names);ax.set_xlim(0,14);ax.set_xticks([0,4,8,12]);ax.xaxis.set_major_formatter(PercentFormatter(100,0))
    ax.set_axisbelow(True);ax.grid(axis='x',alpha=.2)
    ax.set_title(title,pad=10)
fig.savefig(o/'matched.png',dpi=190)
