"""Run from PyCharm. Trains sequentially, reuses completed runs."""
import subprocess,sys
from pathlib import Path
root=Path("D:/Research/audio_deepfake_detection")
train=Path.home()/'AppData/Local/Programs/Python/Python310/python.exe'
asv=Path.home()/'.conda/envs/rawnet2/python.exe'
test=root/'asv05/innovation/held_test.py'
def call(*args):subprocess.run(args,cwd=root,check=True)
if __name__=='__main__':
    call(asv,test,root/'baseline_runs/holdout_A06_20261218_213743_969255')
    if '--check' in sys.argv:sys.exit(0)
    call(train,'-c','import torch; assert torch.cuda.is_available()')
    for tag in ('A03','A05'):
        script=root/f'holdout_{tag.lower()}_asv.py'
        def completed():
            return [p for p in sorted((root/'baseline_runs').glob(f'holdout_{tag}_2*')) if (p/script.name).exists() and (p/script.name).read_bytes()==script.read_bytes() and 'Done. Development results only.' in (p/'log.txt').read_text(encoding='utf8')]
        if not completed():call(train,script)
        folder=completed()[-1]
        call(asv,test,folder)
        print('Results:',folder/'joint_dev.csv',flush=True)
