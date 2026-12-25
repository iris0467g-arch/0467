"""Select epochs on development real voices and A01-A05 before scoring A06."""
import csv, json, sys, hashlib, time
from pathlib import Path
from collections import Counter
import numpy as np

base=Path(__file__).resolve().parent
root=base.parent/'baseline_runs'
out=base/'selection_224'
out.mkdir(exist_ok=True)
runs={m:root/info['folder'] for m,info in json.loads((base/'joint_epoch5/sources.json').read_text())['runs'].items()}
sys.path.insert(0,str(runs['full']))
from eval_metrics import compute_eer
def read(p):
    with open(p,encoding='utf-8-sig') as f:return list(csv.DictReader(f))
def write(p,rows):
    with open(out/p,'w',newline='',encoding='utf8') as f:
        w=csv.DictWriter(f,fieldnames=rows[0].keys());w.writeheader();w.writerows(rows)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def choose():
    proto=[l.split() for l in (runs['full']/'dev.txt').read_text().splitlines()]
    expected={r[1]:(r[3],r[4]) for r in proto}
    assert len(expected)==24844
    assert Counter(x[0] for x in expected.values())=={'-':2548,**{f'A0{i}':3716 for i in range(1,7)}}
    chosen={};records=[]
    for m,r in runs.items():
        assert (r/'dev.txt').read_text()==(runs['full']/'dev.txt').read_text()
        scores=[]
        for ep in range(1,6):
            path=r/f'dev_{ep:02d}.csv'
            data=[v for v in read(path) if v['method']!='A06']
            assert len(data)==21128 and {v['id']:(v['method'],v['label']) for v in data}=={k:v for k,v in expected.items() if v[0]!='A06'}
            real=np.array([float(v['real_score']) for v in data if v['method']=='-'])
            seen=np.array([float(v['real_score']) for v in data if v['method']!='-'])
            eer,th=compute_eer(real,seen)
            if m!='full':
                assert abs(float(read(r/'metrics.csv')[ep-1]['known_EER_percent'])-100*eer)<1e-8
            scores.append(eer)
            records.append(dict(model=m,epoch=ep,known_eer_pct=100*eer,cm_gt=th,sha256=sha(path)))
        chosen[m]=int(np.argmin(scores))+1
        print(m, np.round(np.array(scores)*100,5),'selected',chosen[m],flush=True)
    assert chosen==dict(full=2,holdout=2,control=4)
    write('selection.csv',[dict(**a,selected=int(a['epoch']==chosen[a['model']])) for a in records])
    return chosen,expected

def score():
    chosen,expected=choose()
    import torch,yaml,soundfile as sf
    from model import RawNet
    assert torch.cuda.is_available()
    print(torch.__version__,torch.cuda.get_device_name(0),flush=True)
    torch.manual_seed(42)
    net={};data={};manifest={};missing=[u for u in expected if expected[u][0]=='A06']
    for m,r in runs.items():
        ep=chosen[m]
        ck=r/f'epoch_{ep:02d}.pth'
        assert sha(r/'model.py')==sha(runs['full']/'model.py')
        model=RawNet(yaml.safe_load((r/'model_config_RawNet2.yaml').read_text(encoding='utf8'))['model'],'cuda').cuda()
        model.load_state_dict(torch.load(ck,map_location='cuda',weights_only=True))
        net[m]=model.eval()
        data[m]=read(r/f'dev_{ep:02d}.csv')
        manifest[m]=dict(run=r.name,epoch=ep,weights_sha256=sha(ck),torch=torch.__version__,batch_size=4)
        assert len(data[m])==(24844 if m=='full' else 21128)
    def waves(ids):
        block=[]
        for u in ids:
            x,sr=sf.read('D:/RawNetData/LA/ASVspoof2019_LA_dev/flac/'+u+'.flac',dtype='float32')
            assert sr==16000 and x.ndim==1 and len(x) and np.isfinite(x).all()
            block.append(np.resize(x,64600))
        return torch.from_numpy(np.stack(block)).cuda()
    with torch.no_grad():
        for m in runs:
            groups=[data[m][i:i+4] for i in [0,1024,2548,6264,9980,13696,17412,21124]+([21128,24840] if m=='full' else [])]
            delta=[]
            for g in groups:
                pred=net[m](waves([v['id'] for v in g]),is_test=True)[:,1].cpu().numpy()
                delta.extend(abs(pred-[float(v['real_score']) for v in g]))
            manifest[m].update(checked=len(delta),max_diff=float(max(delta)))
            print(m,'check',len(delta),max(delta),flush=True)
            assert max(delta)<1e-5
        start=time.time()
        for j in range(0,len(missing),4):
            block=missing[j:j+4]
            x=waves(block)
            for m in ('holdout','control'):
                scores=net[m](x,is_test=True)[:,1].cpu().tolist()
                data[m].extend(dict(id=u,method='A06',label='spoof',real_score=v) for u,v in zip(block,scores))
            if j%400==0:print(j+4,len(missing),round(time.time()-start,1),flush=True)
    for m,rows in data.items():
        assert len(rows)==24844 and {r['id']:(r['method'],r['label']) for r in rows}==expected
        assert all(0<=float(r['real_score'])<=1 for r in rows)
        write(m+'.csv',rows)
        manifest[m]['scores_sha256']=sha(out/(m+'.csv'))
    (out/'manifest.json').write_text(json.dumps(manifest,indent=2))
    print('OK',len(missing)*2,flush=True)
if __name__=='__main__':score()
