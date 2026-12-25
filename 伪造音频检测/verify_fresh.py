from pathlib import Path
from collections import Counter
import csv
import sys
import json
import torch,numpy as np,soundfile as sf,yaml
folder=Path("D:/Research/audio_deepfake_detection")/'practice_20261218_182700'
sys.path.insert(0,str(folder))
from model import RawNet
root=Path('D:/RawNetData/LA')
train,dev=([l.split() for l in (folder/(s+'.txt')).read_text().splitlines()] for s in ('train','dev'))
assert (len(train),len(dev))==(1024,512)
for split,sample in [('dev',dev),('train',train)]:
    rows=next(root.glob('*cm_protocols/*'+split+'*')).read_text().splitlines()
    assert len({l[1] for l in sample})==len(sample)
    assert set(map(tuple,sample)) <= set(tuple(l.split()) for l in rows)
    print(split,Counter(l[3] for l in sample))
old=list(csv.DictReader((folder/'scores.csv').open()))
assert [l[1] for l in dev]==[l['id'] for l in old]
device='cuda' if torch.cuda.is_available() else 'cpu'
net=RawNet(yaml.safe_load((folder/'model_config_RawNet2.yaml').read_text(encoding='utf8'))['model'],device).to(device)
net.load_state_dict(torch.load(folder/'epoch1.pth',map_location=device,weights_only=True))
net.eval()
pred=[]
with torch.inference_mode():
    for i in range(0,512,4):
        wave=[]
        for r in dev[i:i+4]:
            x,s=sf.read(root/'ASVspoof2019_LA_dev/flac'/(r[1]+'.flac'),dtype='float32')
            assert s==16000 and x.ndim==1
            wave.append(np.resize(x,64600))
        pred.extend(net(torch.from_numpy(np.stack(wave)).to(device),is_test=True)[:,1].cpu().tolist())
v=np.array(pred); diff=np.abs(v-[float(l['score']) for l in old]).max();print('max difference',diff)
real=np.array([l[-1]=='bonafide' for l in dev])
values=np.sort(v)
assert values[255]<values[256]
t=values[256]
frr=(v[real]<t).sum();far=(v[~real]>=t).sum()
print('equal error',frr,far,t)
ex=[]
for truth in [True,False]:
    for accepted in [True,False]:
        idx=np.where((real==truth)&((v>=t)==accepted))[0]
        j=idx[len(idx)//2];ex.append(old[j])
        print(len(idx),old[j])
(folder/'verified.json').write_text(json.dumps({'n':len(dev),'threshold':t,'max_abs_diff':float(diff),'frr_count':int(frr),'far_count':int(far),'examples':ex},indent=2))
