"""Development only. Uses only cached scores, never reads evaluation data."""
from pathlib import Path
import csv, json, hashlib
from collections import Counter
import numpy as np

HERE = Path(__file__).resolve().parent
OUT = HERE/'selection_224'
OUT.mkdir(exist_ok=True)
RUNS = dict(full='full_20261218_192605_171039', holdout='holdout_A06_20261218_213743_969255',
            control='control_6_20261219_142706_542896')

def read(p):
    with open(p,encoding='utf-8-sig') as f: return list(csv.DictReader(f))
def write(name,data):
    with open(OUT/(name+'.csv'),'w',newline='',encoding='utf8') as f:
        w=csv.DictWriter(f,fieldnames=data[0].keys())
        w.writeheader()
        w.writerows(data)
def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()
def cm_eer_threshold(real,known):
    # Same order and strict acceptance as RawNet2 eval_metrics.compute_eer.
    a=np.r_[real,known]
    ix=np.argsort(a,kind='stable')
    nr=np.cumsum(ix<len(real))
    j=np.argmin(abs(nr/len(real)-(1-(np.arange(1,len(ix)+1)-nr)/len(known))))
    return a[ix[j]]
def frontier(s,c,lab,budget):
    # Only target, nontarget and A01..A05 are passed. For each SV cut take
    # the highest CM cut that keeps the required number of target accepts.
    t=lab=='target'; n=lab=='nontarget'; a=lab=='spoof'
    keep=t.sum()-budget
    opts=[]
    for ts in np.unique(np.sort(s[t])[:budget+1]):
        sv=s>=ts
        eligible=np.sort(c[sv&t])
        tc=eligible[-keep]
        yes=sv&(c>=tc)
        rejected=(t&~yes).sum()
        nfa=(n&yes).sum(); afa=(a&yes).sum()
        cost=int(nfa*a.sum()+afa*n.sum())
        opts.append(dict(sv_ge=float(ts),cm_ge=float(tc),rejected=int(rejected),nt_fa=int(nfa),
                         known_fa=int(afa),objective_pct=50*cost/(n.sum()*a.sum()),cost=cost))
    best=min(opts,key=lambda o:(abs(o['rejected']-budget),o['cost'],-o['sv_ge'],-o['cm_ge']))
    assert best['rejected']==budget
    return best,opts

rows=read(HERE/'dev_scores.csv')
lab=np.array([r['label'] for r in rows])
att=np.array([r['attack'] for r in rows])
aud=np.array([r['audio'] for r in rows])
claim=np.array([r['claim'] for r in rows])
target=lab=='target'; nt=lab=='nontarget'; fake=lab=='spoof'; a6=att=='A06'
known=fake&~a6
groups={'target':target,'nontarget':nt,'A01-A05':known,'spoof':fake}
groups.update({f'A0{i}':att==f'A0{i}' for i in range(1,7)})
assert [int(g.sum()) for g in groups.values()]==[1484,5768,18580,22296]+[3716]*6
assert len(set(aud[fake]))==22296 and len(set(zip(claim,aud)))==len(rows)==29548
protocol=next(Path('D:/RawNetData/LA').glob('*asv_protocols/*dev.gi.trl.txt'))
assert [l.split() for l in protocol.read_text().splitlines()]==[[r[k] for k in ('claim','audio','attack','label')] for r in rows]
manifest={'asv_sha256':digest(HERE/'dev_scores.csv'),'runs':{}}
cm={};trains={};cuts=[]
selected=json.loads((OUT/'manifest.json').read_text())
for model,folder in RUNS.items():
    root=HERE.parent/'baseline_runs'/folder
    cfg=json.loads((root/'run.json').read_text())
    assert cfg['epochs']==5 and cfg['seed']==42
    ep=selected[model]['epoch']
    assert folder==selected[model]['run']
    m=read(root/'metrics.csv')[ep-1]
    assert int(m['epoch'])==ep
    trains[model]=[r.split() for r in (root/'train.txt').read_text().splitlines()]
    train=trains[model]
    assert len(set(r[1] for r in train))==len(train)==cfg['train_size']
    proto={r[1]:(r[3],r[4]) for r in map(str.split,(root/'dev.txt').read_text().splitlines())}
    assert digest(OUT/(model+'.csv'))==selected[model]['scores_sha256']
    data=read(OUT/(model+'.csv'))
    meta={r['id']:(r['method'],r['label']) for r in data}
    assert len(data)==len(meta)==24844 and meta==proto
    if model=='full':common=meta
    assert common==meta
    assert all(meta[u]==((a,'spoof') if l=='spoof' else ('-','bonafide')) for u,a,l in zip(aud,att,lab))
    assert not set(r[1] for r in train).intersection(meta)
    score={r['id']:float(r['real_score']) for r in data}
    arr=np.array(list(score.values()))
    tag=np.array([r['method'] for r in data])
    assert np.isfinite(arr).all() and ((0<=arr)&(arr<=1)).all()
    real=arr[tag=='-']; seen=arr[(tag!='-')&(tag!='A06')]
    assert (len(real),len(seen))==(2548,18580)
    orig=cm_eer_threshold(real,seen)
    fixed=np.sort(real)[49]
    if model!='full':
        assert np.isclose(orig,float(m['threshold']),atol=1e-12,rtol=0)
    for rule,cut in [('cm_eer',orig),('cm50',fixed)]:
        accepted=int((arr[tag=='A06']>cut).sum())
        if rule=='cm50':assert (real<=cut).sum()==50
        cuts.append(dict(model=model,rule=rule,cm_gt=cut,real_rejected=(real<=cut).sum(),a06_accepted=accepted))
    cm[model]=(np.array([score[u] for u in aud]),orig,fixed)
    manifest['runs'][model]=dict(folder=folder,epoch=ep,train_counts=Counter(r[3] for r in train),
          hashes={p:digest(root/p) for p in [f'dev_{ep:02d}.csv','train.txt','dev.txt','run.json','metrics.csv']})
assert all((a[0],a[-1])==(b[0],b[-1]) for a,b in zip(trains['holdout'],trains['control']))
assert len(trains['control'])==len(trains['holdout'])==21580
assert sum(a!=b for a,b in zip(trains['holdout'],trains['control']))==3166
assert [sum(r[3]=='A06' for r in trains[k]) for k in RUNS]==[3800,0,3166]
assert sorted(r[1] for r in trains['full'] if r[3]!='A06')==sorted(r[1] for r in trains['holdout'])
write('cm_check',cuts)
(OUT/'sources.json').write_text(json.dumps(manifest,indent=2),encoding='utf8')

details=[];summary=[];grid=[];speakers=[];errors=[]
for template in ('local','normalized'):
    s=np.array([r[template] for r in rows],dtype=np.float32)
    rates=read(HERE/(template+'_rates.csv'))
    base_th=np.float32(rates[0]['threshold'])
    base=s>=base_th
    assert all((base&groups[r['group']]).sum()==int(r['accepted']) for r in rates)
    budget=int((target&~base).sum())
    def report(model,rule,ts,tc,passed):
        sv=s>=ts
        both=sv&passed
        key=dict(template=template,model=model,rule=rule)
        out=dict(**key,sv_ge=float(ts),cm_compare=('none' if tc is None else '>=' if rule=='matched' else '>'),cm_cut=tc)
        for name,mask in groups.items():
            n=int(mask.sum())
            yes=int((both&mask).sum())
            details.append(dict(**key,group=name,n=n,sv_accept=(mask&sv).sum(),cm_accept=(mask&passed).sum() if tc is not None else '',
                                accepted=yes,accept_pct=100*yes/n,blocked_vs_asv=(mask&base&~both).sum(),added_vs_asv=(mask&~base&both).sum()))
            out[name+'_errors']=n-yes if name=='target' else yes
            out[name+'_pct']=100*out[name+'_errors']/n
        summary.append(out)
        if rule in ('matched','sv'):
            assert out['target_errors']==budget
            for sp in sorted(set(claim)):
                for name,mask in groups.items():
                    q=mask&(claim==sp)
                    speakers.append(dict(**key,speaker=sp,group=name,n=q.sum(),accepted=(q&both).sum()))
            for i in np.flatnonzero(a6|target):
                errors.append(dict(**key,claim=claim[i],audio=aud[i],group=att[i] if a6[i] else 'target',accepted=int(both[i])))
    report('asv','sv',base_th,None,np.ones(len(rows),bool))
    for k,(c,orig,fixed) in cm.items():
        report(k,'cm_eer',base_th,orig,c>orig)
        report(k,'cm50',base_th,fixed,c>fixed)
        best,opts=frontier(s[~a6],c[~a6],lab[~a6],budget)
        grid.extend(dict(template=template,model=k,selected=o is best,**o) for o in opts)
        report(k,'matched',best['sv_ge'],best['cm_ge'],c>=best['cm_ge'])
        assert summary[-1]['nontarget_errors']==best['nt_fa'] and summary[-1]['A01-A05_errors']==best['known_fa']
write('summary',summary)
write('group_counts',details)
write('threshold_search',grid)
write('speaker_counts',speakers)
write('paired_decisions',errors)
frozen=[r for r in summary if r['rule'] in ('matched','sv')]
(OUT/'thresholds.json').write_text(json.dumps([{k:r[k] for k in ('template','model','sv_ge','cm_compare','cm_cut')} for r in frozen],indent=2))
for r in summary:
    print(r['template'],r['model'],r['rule'],*[r[k+'_errors'] for k in ['target','nontarget','A01-A05','A06','spoof']])
