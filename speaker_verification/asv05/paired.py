from pathlib import Path
import csv
import numpy as np
from scipy.special import softmax
from scipy.stats import spearmanr
from scipy.interpolate import interp1d
from scipy.optimize import brentq
from sklearn.metrics import roc_curve

def read(path):
    with open(path) as f: return list(csv.DictReader(f))
def unit(a): return a/np.linalg.norm(a,axis=-1,keepdims=True)
def metrics(t):
    x=np.einsum('ij,ij->i',test,unit(np.stack(t))[idx])
    f,r,_=roc_curve(pos,x)
    curve=interp1d(f,r)
    e=brentq(lambda z:1-z-curve(z),0,1)
    return np.array([e,(x[pos]<th).mean(),(x[~pos]>=th).mean()])*100,x

d={}
for p in Path('.').glob('part*.npz'):
    with np.load(p) as z:d.update(zip(z['ids'],z['x']))
reg={s:l.split(',') for p in Path('D:/RawNetData/LA').glob('*asv_protocols/*dev.*.trn.txt') for s,l in (line.split() for line in p.read_text().splitlines())}
owner={u:s for s,us in reg.items() for u in us}
sp=list(reg)
rows=[l for l in read('dev_scores.csv') if l['label']!='spoof']
test=unit(np.stack([d[l['audio']] for l in rows]))
idx=np.array([sp.index(l['claim']) for l in rows])
pos=np.array([l['label']=='target' for l in rows])
th=float(read('stability.csv')[0]['threshold'])
assert len(rows)==7252 and len(sp)==10
groups={}
detail=[]
weights=[]
for row in read('combinations.csv'):
    n,j=row['n'],row['repeat']
    if n=='1':continue
    sets={s:[] for s in sp}
    for u in row['template_ids'].split():sets[owner[u]].append(u)
    eq=[];wt=[];cons=[]
    for s,us in sets.items():
        assert len(set(us))==len(us)==(len(reg[s]) if n=='all' else int(n))
        a=unit(np.stack([d[u] for u in us]))
        sim=a@a.T
        np.fill_diagonal(sim,0)
        c=sim.sum(1)/(len(a)-1)
        w=softmax(c)
        eq.append(a.mean(0));wt.append(w@a);cons.append(c.mean())
        weights.extend([n,j,s,u,v,b] for u,v,b in zip(us,c,w))
    m,x=metrics(eq);b,y=metrics(wt)
    assert abs(m[0]-float(row['eer_pct']))<1e-6
    groups.setdefault(n,[]).append([*m,*b])
    for i,s in enumerate(sp):
        mask=pos&(idx==i)
        detail.append([n,j,s,cons[i],x[mask].mean(),y[mask].mean(),100*(x[mask]<th).mean(),100*(y[mask]<th).mean()])
def save(name,header,lines):
    with open(name+'.csv','w',newline='') as f:
        w=csv.writer(f);w.writerow(header.split());w.writerows(lines)
save('weights','n repeat claim audio consistency weight',weights)
save('paired_speakers','n repeat claim consistency equal_score weighted_score equal_frr weighted_frr',detail)
summary=[]
for n,g in groups.items():
    a=np.array(g)
    delta=a[:,3]-a[:,0]
    summary.append([n,len(a),*a.mean(0),a[:,0].std(),a[:,3].std(),(delta<-1e-7).sum(),(delta>1e-7).sum()])
    print(n,np.round(summary[-1][2:],4))
save('paired_results','n repeats eq_eer eq_frr eq_far wt_eer wt_frr wt_far eq_sd wt_sd wins losses',summary)
save('paired_trials','n repeat eq_eer eq_frr eq_far wt_eer wt_frr wt_far',([n,i,*a] for n,g in groups.items() for i,a in enumerate(g)))
corr=[]
for s in sp:
    a=np.array([r[3:] for r in detail if r[0]=='3' and r[2]==s])
    corr.append([s,spearmanr(a[:,0],a[:,1]).statistic,a[:,3].mean(),a[:,4].mean(),a[:,1].std(),a[:,2].std()])
    print(s,np.round(corr[-1][1:],3))
save('consistency_3','claim rho_score eq_frr wt_frr eq_score_sd wt_score_sd',corr)

# Exhaust all single recordings within each identity. Full-template threshold stays fixed.
single=[]
for i,s in enumerate(sp):
    mask=pos&(idx==i)
    other=(~pos)&(idx==i)
    a=unit(np.stack([d[u] for u in reg[s]]))
    for j,u in enumerate(reg[s]):
        subset=np.delete(a,j,axis=0)
        z=test@a[j]
        without=test@unit(subset.mean(0))
        single.append([s,u,(subset@a[j]).mean(),mask.sum(),100*(z[mask]<th).mean(),100*(z[other]>=th).mean(),100*(without[mask]<th).mean()])
save('single_recordings','claim audio consistency targets single_frr single_far leave_one_out_frr',single)
assert len(single)==142
for r in sorted(single,key=lambda r:-r[4])[:4]:print(r)
