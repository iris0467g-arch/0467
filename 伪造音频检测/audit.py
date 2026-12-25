from pathlib import Path as P
import numpy as np,csv,tarfile,collections
root=P('D:/RawNetData/LA')
old=P('D:/Research/rawnet2-antispoofing-main')
def eer(pos,neg):
 x=np.array(pos+neg);i=np.argsort(x);k=np.r_[0,np.where(np.diff(x[i])!=0)[0]+1,len(x)]
 r=np.r_[0,np.cumsum(i<len(pos))][k];a=r/len(pos);b=1-(k-r)/len(neg);j=np.argmin(abs(a-b))
 return round(50*(a[j]+b[j]),4)
for s in ['train','dev','eval']:
 d={l.split()[1]:l.split()[3:] for l in next(root.glob('*cm_protocols/*'+s+'*')).read_text().splitlines()}
 files={p.stem for p in (root/('ASVspoof2019_LA_'+s)/'flac').glob('*.flac')}
 print(s,len(d),len(files),len(files^d.keys()),sum(v[1]=='bonafide' for v in d.values()),flush=True)
 if s=='train':continue
 scores=[l.split() for l in (old/(s+'_CM_scores.txt')).read_text().splitlines()]
 assert len(scores)==len(d) and {v[0] for v in scores}==d.keys()
 g=collections.defaultdict(list)
 for v in scores:g[d[v[0]][0]].append(float(v[-1]))
 real=g.pop('-');print('CM',eer(real,sum(g.values(),[])),sorted((k,eer(real,v)) for k,v in g.items()))
 a=collections.defaultdict(list)
 for l in next(root.glob('*asv_scores/*'+s+'*')).read_text().splitlines():
  _,y,x=l.split();a[y].append(float(x))
 print('ASV',s,{k:len(v) for k,v in a.items()},eer(a['target'],a['nontarget']),flush=True)
for f in P('E:/ResearchData/AT-ADD').glob('*.tar'):
 s=f.stem.split('_')[-1];d=list(csv.DictReader(open(f.parent/'label'/(s+'.csv'))))
 with tarfile.open(f) as t: names=[P(m.name).name for m in t if m.name.endswith('.flac')]
 print(s,len(names),len(d),len(set(names)^{r['name'] for r in d}),collections.Counter(r['label'] for r in d),flush=True)
