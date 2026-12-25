import csv,numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
def read(f):
    with open(f+'.csv') as p:return list(csv.DictReader(p))
plt.rcParams.update({'font.family':'Microsoft YaHei','font.size':10,'axes.spines.top':False,'axes.spines.right':False})
fig,ax=plt.subplots(1,2,figsize=(11,4.5),layout='constrained')
g=[r for r in read('combinations') if r['n']=='1']
bad=np.array([any(u in r['template_ids'] for u in ['LA_D_A9509678','LA_D_A9163645']) for r in g])
colors=['#235181','#008779','#bf5a17']
with open('window_sensitivity.csv','w',newline='') as f:
    w=csv.writer(f);w.writerow(['method','selected','rounds','mean_eer'])
    for i,(m,name) in enumerate(zip(['head','mean3','whole'],['首段','三段平均','整段'])):
        a=np.array([float(r['eer']) for r in read('window_trials') if r['n']=='1' and r['method']==m])
        for b in [True,False]:w.writerow([m,b,sum(bad==b),a[bad==b].mean()])
        y=[float(r['eer']) for r in read('window_summary') if r['method']==m]
        ax[0].plot(range(7),y,'o-',label=name,color=colors[i])
        y=[a[bad].mean(),a[~bad].mean()]
        bars=ax[1].bar(np.arange(2)+(i-1)*.25,y,.23,color=colors[i],label=name)
        ax[1].bar_label(bars,fmt='%.2f',padding=3)
ax[0].set_xticks(range(7),['1','3','5','7','9','11','全部'])
ax[0].set_xlabel('每人注册录音数')
ax[0].set_title('不同注册条数下的平均 EER')
ax[1].set_title('单条注册时，两条高误拒录音的影响')
ax[1].set_xticks([0,1],['抽中任一条（20轮）','均未抽中（80轮）'])
ax[1].set_ylim(0,9.5)
for a in ax:
    a.set_ylabel('平均 EER（%）')
    a.grid(axis='y',alpha=.18);a.set_axisbelow(True);a.legend(frameon=False)
fig.savefig('window_results.png',dpi=180)
