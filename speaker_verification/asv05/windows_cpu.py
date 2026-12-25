from pathlib import Path
import torch, numpy as np, soundfile as sf
from official.ECAPATDNN.model import ECAPA_TDNN
torch.set_num_threads(2)
net=ECAPA_TDNN(C=1024)
w=torch.load('official/ECAPATDNN/exps/pretrain.model',map_location='cpu',weights_only=True)
net.load_state_dict({k:w['speaker_encoder.'+k] for k in net.state_dict()})
net.eval()
root=Path('D:/RawNetData/LA')
ids=sorted(u for p in root.glob('*asv_protocols/*dev.*.trn.txt') for line in p.read_text().splitlines() for u in line.split()[1].split(','))
assert len(set(ids))==len(ids)==142
N=64600
windows=[];seconds=[];whole=[]
for u in ids:
    x,r=sf.read(root/'ASVspoof2019_LA_dev/flac'/(u+'.flac'),dtype='float32')
    assert r==16000 and x.ndim==1 and len(x)
    seconds.append(len(x)/r)
    whole.append(x)
    if len(x)<N:x=np.resize(x,N)
    for i in (0,(len(x)-N)//2,len(x)-N):windows.append(x[i:i+N])
with torch.inference_mode():
    def encode(xs):return net(torch.from_numpy(np.stack(xs)),aug=False).numpy()
    seg=np.concatenate([encode(windows[i:i+8]) for i in range(0,len(windows),8)]).reshape(len(ids),3,-1)
    full=np.concatenate([encode([x]) for x in whole])
np.savez('enroll_windows.npz',ids=ids,seconds=seconds,seg=seg,full=full)
print(seg.shape,full.shape,min(seconds),max(seconds))
