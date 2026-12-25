from joint import *
from evaluate import reg,unit
d={}
for p in Path('.').glob('part*.npz'):
    with np.load(p) as z:
        d.update(zip(z['ids'],z['x']))
sp=list(reg)
v=[unit(np.stack([d[u] for u in reg[s]])) for s in sp]
test=unit(np.stack([d[l['audio']] for l in rows if l['label']!='spoof']))
idx=np.array([sp.index(l['claim']) for l in rows if l['label']!='spoof'])
pos=target[h]
base=np.array([float(l['normalized']) for l in rows])[h]
th=threshold(pos,base)
rng=np.random.default_rng(20261219)
orders=[[rng.permutation(len(a)) for a in v] for _ in range(100)]
with open('combinations.csv','w',newline='') as f,open('stability.csv','w',newline='') as g:
    w=csv.writer(f);u=csv.writer(g)
    w.writerow(['n','repeat','eer_pct','frr_pct','far_pct','template_ids'])
    u.writerow(['n','mean_eer_pct','sd_eer_pp','mean_frr_pct','mean_far_pct','target_flip_pct','nontarget_flip_pct','threshold'])
    for n in [1,3,5,7,9,11,19]:
        vals=[];pred=[]
        for j,order in enumerate(orders[:1 if n==19 else 100]):
            t=unit(np.stack([a[o[:n]].mean(0) for a,o in zip(v,order)]))
            scores=np.einsum('ij,ij->i',test,t[idx])
            if n==19:assert np.max(abs(scores-base))<1e-5
            accept=scores>=th
            vals.append([eer(pos,scores),100*(~accept[pos]).mean(),100*accept[~pos].mean()])
            pred.append(accept)
            w.writerow([n if n<19 else 'all',j,*vals[-1],' '.join(reg[s][i] for s,o in zip(sp,order) for i in o[:n])])
        flip=np.any(pred,0)!=np.all(pred,0)
        e,r,a=np.mean(vals,0)
        row=[n if n<19 else 'all',e,np.std(vals,axis=0)[0],r,a,100*flip[pos].mean(),100*flip[~pos].mean(),th]
        u.writerow(row);print(*row[:5])
