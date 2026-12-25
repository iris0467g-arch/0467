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
print('id,label,score,old_score')
for y in ['bonafide','spoof']:
 for _,k,_,_,label in [v for v in rows if v[-1]==y][:4]:
  x,s=sf.read(r/'ASVspoof2019_LA_dev/flac'/(k+'.flac'),dtype='float32')
  assert s==16000 and x.ndim==1
  with torch.no_grad():score=net(torch.from_numpy(np.resize(x,64600))[None].to(device),torch.tensor([int(y=='bonafide')],device=device),is_test=True)[0,1].item()
  print(k,y,score,old[k],sep=',')
