from pathlib import Path
import numpy as np, torch, soundfile as sf
from concurrent.futures import ThreadPoolExecutor
from official.ECAPATDNN.model import ECAPA_TDNN
root=Path('D:/RawNetData/LA/ASVspoof2019_LA_dev/flac')
def read(p):
    x,r=sf.read(p,dtype='float32')
    assert r==16000 and x.ndim==1 and len(x) and np.isfinite(x).all(),p
    return np.resize(x,64600) if len(x)<64600 else x[:64600]
net=ECAPA_TDNN(C=1024)
d=torch.load('official/ECAPATDNN/exps/pretrain.model',map_location='cpu',weights_only=True)
net.load_state_dict({k:d['speaker_encoder.'+k] for k in net.state_dict()})
net.eval().cuda()
files=sorted(root.glob('*.flac'))
with torch.inference_mode(),ThreadPoolExecutor(5) as pool:
    for i in range(0,len(files),1200):
        dest=Path(f'part{i:05}.npz')
        if dest.exists(): continue
        chunk=files[i:i+1200]
        out=[]
        for j in range(0,len(chunk),30):
            x=np.stack(list(pool.map(read,chunk[j:j+30])))
            out.append(net(torch.from_numpy(x).cuda(),aug=False).cpu().numpy())
        np.savez(dest,ids=[p.stem for p in chunk],x=np.concatenate(out))
        print(i+len(chunk),flush=True)
