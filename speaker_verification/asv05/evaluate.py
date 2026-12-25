from pathlib import Path
import csv,pickle,sys
import numpy as np
from official.metrics import get_all_EERs
from sklearn.metrics import roc_curve
base=Path('D:/RawNetData/LA')
def rows(p): return [line.split() for line in p.read_text().splitlines() if line.strip()]
tr=rows(next(base.glob('*asv_protocols/*dev.gi.trl.txt')))
assert tr==rows(next(Path('official/protocols').glob('*dev.gi.trl.txt')))
reg={s:l.split(',') for p in base.glob('*asv_protocols/*dev.*.trn.txt') for s,l in rows(p)}
cm={l[1]:l[-2:] for l in rows(next(base.glob('*cm_protocols/*dev.trl.txt')))}
en=set(sum(reg.values(),[]))
assert len(en)==142 and not en.intersection(cm) and len(cm)==24844
assert all(s in reg and (cm[u]==[a,'spoof'] if k=='spoof' else cm[u][-1]=='bonafide') for s,u,a,k in tr)
class Reader(pickle.Unpickler):
    def find_class(self,m,n):
        if (m,n) not in [('numpy.core.multiarray','_reconstruct'),('numpy','ndarray'),('numpy','dtype')]: raise ValueError(m,n)
        return super().find_class(m,n)
def load(name):
    with open('official/embeddings/'+name+'_dev.pk','rb') as f:return Reader(f).load()
def unit(x):return x/np.linalg.norm(x,axis=-1,keepdims=True)
def score(d,t):
    return np.einsum('ij,ij->i',unit(np.stack([t[s] for s,*_ in tr])),unit(np.stack([d[u] for _,u,*_ in tr])))
labels=np.array([l[-1] for l in tr])
def report(name,x):
    print(name,'SASV SV SPF %',100*np.array(get_all_EERs(x,labels)))
    h=labels!='spoof'
    f,t,r=roc_curve(labels[h]=='target',x[h],drop_intermediate=False)
    th=r[np.argmin(abs(f+t-1))]
    print('threshold',th)
    a=np.array([l[2] for l in tr])
    with open(name+'_rates.csv','w',newline='') as file:
        w=csv.writer(file);w.writerow(['group','n','accepted','accept_pct','threshold'])
        for k in ['target','nontarget','spoof']+sorted(set(a[~h])):
            y=x[(labels==k)|(a==k)]>=th
            print(k,len(y),y.sum(),round(y.mean()*100,3))
            w.writerow([k,len(y),y.sum(),y.mean()*100,th])
ref=score(load('asv_embd'),load('spk_model'))
report('official',ref)
if __name__=='__main__' and 'local' in sys.argv:
    d={}
    for p in Path('.').glob('part*.npz'):
        with np.load(p) as z:d.update(zip(z['ids'],z['x']))
    assert set(d)==en.union(cm)
    t={s:np.stack([d[u] for u in us]) for s,us in reg.items()}
    x=score(d,{s:v.mean(0) for s,v in t.items()})
    report('local',x)
    print('max abs difference',abs(x-ref).max())
    y=score(d,{s:unit(v).mean(0) for s,v in t.items()})
    report('normalized',y)
    with open('dev_scores.csv','w',newline='') as f:
        w=csv.writer(f);w.writerow(['claim','audio','attack','label','official','local','normalized'])
        w.writerows([*l,*v] for l,*v in zip(tr,ref,x,y))
