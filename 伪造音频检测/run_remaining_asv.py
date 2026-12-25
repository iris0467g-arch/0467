from pathlib import Path
import subprocess,sys
root=Path(__file__).resolve().parent
asv=Path.home()/'.conda/envs/rawnet2/python.exe'
check=root/'asv05/innovation/budget_check.py'
src=(root/'holdout_a03_asv.py').read_text(encoding='utf-8-sig')
for i in [1,2,4]:
    tag=f'A0{i}'
    path=root/f'holdout_{tag.lower()}_asv.py'
    code=''.join(line if 'for tag in [' in line else line.replace('A03',tag).replace('or i!=3','or i!='+str(i)) for line in src.splitlines(True))
    if path.exists():assert path.read_text(encoding='utf8')==code
    else:path.write_text(code,encoding='utf8')
    compile(code,str(path),'exec')
    if '--prepare' in sys.argv:continue
    runs=list((root/'baseline_runs').glob('holdout_'+tag+'_2*'))
    if not runs:subprocess.run([sys.executable,'-u',path],cwd=root,check=True)
    run,=(root/'baseline_runs').glob('holdout_'+tag+'_2*')
    assert 'Done. Development results only.' in (run/'log.txt').read_text(encoding='utf8')
    subprocess.run([asv,check,tag],cwd=root,check=True)
if '--prepare' not in sys.argv:
    subprocess.run([asv,check,'A01','A02','A04'],cwd=root,check=True)
    print('All finished')
