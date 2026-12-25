import csv
from pathlib import Path
import numpy as np
from scipy.interpolate import interp1d
from scipy.optimize import brentq
from sklearn.metrics import roc_curve

def read(p):
    with open(p) as f:return list(csv.DictReader(f))
def save(p,header,data):
    with open(p+'.csv','w',newline='') as f:
        w=csv.writer(f);w.writerow(header.split());w.writerows(data)
def unit(x):return x/np.linalg.norm(x,axis=-1,keepdims=True)
def eer(scores):
    a,b,_=roc_curve(pos,scores)
    curve=interp1d(a,b)
    return 100*brentq(lambda z:1-z-curve(z),0,1)

d={}
for p in Path('.').glob('part*.npz'):
    with np.load(p) as z:d.update(zip(z['ids'],z['x']))
z=np.load('enroll_windows.npz')
ids=z['ids'];lookup={u:i for i,u in enumerate(ids)}
owner={r['audio']:r['claim'] for r in read('single_recordings.csv')}
assert set(owner)==set(ids)
speakers=sorted(set(owner.values()))
rows=[r for r in read('dev_scores.csv') if r['label']!='spoof']
pos=np.array([r['label']=='target' for r in rows])
test=unit(np.stack([d[r['audio']] for r in rows]))
idx=np.array([speakers.index(r['claim']) for r in rows])
th=float(read('stability.csv')[0]['threshold'])
seg=unit(z['seg'])
original=unit(np.stack([d[u] for u in ids]))
print('min CPU vs GPU cosine',np.min((original*seg[:,0]).sum(1)))
assert np.min((original*seg[:,0]).sum(1))>.999
methods={'head':original,'middle':seg[:,1],'tail':seg[:,2],'mean3':unit(seg.mean(1)),'whole':unit(z['full'])}
groups={}
for r in read('combinations.csv'):
    sel=[lookup[u] for u in r['template_ids'].split()]
    split=[np.array([i for i in sel if owner[ids[i]]==s]) for s in speakers]
    assert all(len(a)>0 for a in split)
    groups.setdefault(r['n'],[]).append((r,split))
summary=[];trials=[];single=[];bysp=[]
for name,v in methods.items():
    for i,u in enumerate(ids):
        mask=idx==speakers.index(owner[u])
        accept=test[mask]@v[i]>=th
        single.append([name,owner[u],u,z['seconds'][i],100*(~accept[pos[mask]]).mean(),100*accept[~pos[mask]].mean()])
    for n,g in groups.items():
        vals=[];dec=[]
        for r,split in g:
            t=unit(np.stack([v[a].mean(0) for a in split]))
            x=np.einsum('ij,ij->i',test,t[idx])
            accept=x>=th
            val=[eer(x),100*(~accept[pos]).mean(),100*accept[~pos].mean()]
            if name=='head':assert abs(val[0]-float(r['eer_pct']))<1e-6
            vals.append(val);dec.append(accept)
            trials.append([name,n,r['repeat'],*val])
        dec=np.stack(dec)
        for i,s in enumerate(speakers):
            bysp.append([name,n,s,100*(~dec[:,pos&(idx==i)]).mean(),100*dec[:,(~pos)&(idx==i)].mean()])
        delta=np.array(vals)[:,0]-[float(r['eer_pct']) for r,_ in g]
        line=[name,n,*np.mean(vals,0),np.std(vals,0)[0],(delta<-1e-6).sum(),(delta>1e-6).sum()]
        summary.append(line)
        if n in ['1','3','all']:print(name,n,np.round(line[2:],4))
save('window_summary','method n eer frr far sd wins losses',summary)
save('window_trials','method n repeat eer frr far',trials)
save('window_single','method claim audio seconds frr far',single)
save('window_speakers','method n claim frr far',bysp)
