import sys,torch,numpy as np,yaml,soundfile as sf
from pathlib import Path
base=Path('D:/Research/rawnet2-antispoofing-main')
sys.path.insert(0,str(base))
from model import RawNet
r=Path('D:/RawNetData/LA')
device='cuda' if torch.cuda.is_available() else 'cpu'
net=RawNet(yaml.safe_load((base/'model_config_RawNet2.yaml').read_text(encoding='utf8'))['model'],device).to(device)
net.load_state_dict(torch.load(base/'models/model_logical_CCE_4_4_0.0001/epoch_3.pth',map_location=device,weights_only=True))
net.eval()
old=dict(l.split() for l in (base/'dev_CM_scores.txt').read_text().splitlines())
rows=[l.split() for l in next(r.glob('*cm_protocols/*dev*')).read_text().splitlines()]
import csv,time
from concurrent.futures import ThreadPoolExecutor
out=Path("D:/Research/audio_deepfake_detection")
def read(row):
    x,s=sf.read(r/'ASVspoof2019_LA_dev/flac'/(row[1]+'.flac'),dtype='float32')
    assert s==16000 and x.ndim==1 and len(x)>0
    return np.resize(x,64600)
assert len(rows)==len({row[1] for row in rows})==24844
start=time.time()
scores=[]
def log(t):
    print(t,flush=True)
    with open(out/'dev_log.txt','a') as f:print(t,file=f)
log(f'{device} {torch.__version__} start')
with open(out/'dev_new.csv','w',newline='') as f, ThreadPoolExecutor(4) as pool,torch.inference_mode():
    w=csv.writer(f);w.writerow(['id','attack','label','score','old_score'])
    for i in range(0,len(rows),16):
        batch=rows[i:i+16]
        x=torch.from_numpy(np.stack(list(pool.map(read,batch)))).to(device)
        y=torch.tensor([int(b[-1]=='bonafide') for b in batch],device=device)
        pred=net(x,y,is_test=True)[:,1].cpu().tolist()
        for b,v in zip(batch,pred):
            w.writerow([b[1],b[3],b[4],v,old[b[1]]]);scores.append(v)
        if i%1600==0: f.flush();log(f'{len(scores)} / {len(rows)} in {time.time()-start:.1f}s')
a=np.array(scores);assert len(a)==24844 and np.isfinite(a).all()
real=np.array([b[-1]=='bonafide' for b in rows])
def evaluate(mask):
    x=a[mask];y=real[mask];order=x.argsort()
    k=np.r_[0,np.flatnonzero(np.diff(x[order]))+1,len(x)]
    miss=np.r_[0,np.cumsum(y[order])][k]
    fr=miss/y.sum();fa=1-(k-miss)/(~y).sum();j=np.argmin(abs(fr-fa))
    return f'EER={50*(fr[j]+fa[j]):.4f}% FR={miss[j]} FA={(~y).sum()-k[j]+miss[j]} threshold={x[order[k[j]]]:.7f}'
log(f'{len(a)} samples, real={real.sum()}, fake={(~real).sum()}, time={time.time()-start:.1f}s')
log(evaluate(np.ones(len(a),dtype=bool)))
for g in sorted(set(b[3] for b in rows)-{'-'}):
    log(g+' '+evaluate(real|np.array([b[3]==g for b in rows])))
log(f'mean abs score difference={np.abs(a-[float(old[b[1]]) for b in rows]).mean():.8f}')

