from pathlib import Path
import csv
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter
p=Path(__file__).resolve().parent/'selection_224'
with open(p/'joint_comparison.csv') as f:
    rows={(v['model'],v['condition']):v for v in csv.DictReader(f) if v['template']=='local' and v['rule']=='matched'}
assert len(rows)==6 and all(int(r['target_errors'])==28 for r in rows.values())
plt.rcParams.update({'font.family':'Microsoft YaHei','font.size':11,'axes.spines.top':False,'axes.spines.right':False})
fig,axs=plt.subplots(1,3,figsize=(12,4.45))
fig.subplots_adjust(left=.093,right=.98,bottom=.20,top=.72,wspace=.20)
fig.text(.02,.915,'同样误拒 28 次本人试验时，选轮怎样影响联合核验？',size=16,weight='bold',color='#172D4B')
fig.text(.02,.828,'ASVspoof 2019 LA 开发集　　补充实验按 A01 至 A05 合并 EER 最低选轮，三组分别取第 2、2、4 轮。',color='#405469')
for j,(ax,k,title) in enumerate(zip(axs,['A06','A01-A05','spoof'],['A06','A01 至 A05 合并','全部伪造'])):
    for name,color,offset,legend in [('main','#8498AB',.17,'主实验：固定第 5 轮'),('sensitivity','#057D78',-.17,'补充实验：按开发集选轮')]:
        vals=[float(rows[(model,name)][k+'_pct']) for model in ['full','holdout','control']]
        b=ax.barh([y+offset for y in [2,1,0]],vals,.30,color=color,label=legend)
        ax.bar_label(b,labels=[f'{v:.2f}%' for v in vals],padding=3,fontsize=10)
    ax.set_yticks([2,1,0],['完整组','留出组','等量组'] if j==0 else ['']*3)
    ax.set_xlim(0,14);ax.set_xticks([0,4,8,12]);ax.xaxis.set_major_formatter(PercentFormatter(100,0))
    ax.set_axisbelow(True);ax.grid(axis='x',alpha=.18);ax.tick_params(length=0,pad=6)
    ax.spines[['bottom','left']].set_color('#CCD4DB');ax.set_title(title+'误接受率',fontsize=12,pad=10)
fig.legend(*axs[0].get_legend_handles_labels(),loc='lower center',ncol=2,frameon=False,bbox_to_anchor=(.5,.006))
fig.savefig(p/'epoch_comparison.png',dpi=170)
