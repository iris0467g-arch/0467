"""构建开题报告中的可行性示例，只写协议，不复制或改动原始语音。"""
from pathlib import Path
from collections import Counter, defaultdict
from random import Random
from hashlib import sha256
import json

root = Path('D:/RawNetData/LA')
dest = Path("D:/Research/audio_deepfake_detection")/'protocols'/'holdout_A06_example'
dest.mkdir(exist_ok=True, parents=True)

def read_rows(pattern):
    return [tuple(line.split()) for line in next(root.glob(pattern)).read_text().splitlines() if line.strip()]

def save(name, rows):
    assert len(rows) == len(set(row[1] for row in rows))
    (dest/name).write_text(''.join(' '.join(row)+'\n' for row in rows),encoding='ascii')

train = read_rows('*cm_protocols/*.train.*')
dev = read_rows('*cm_protocols/*.dev.*')
train_ids = sorted(set(row[0] for row in train))
assert len(train_ids) == 20
assert not set(train_ids) & set(row[0] for row in dev)
train_real = [row for row in train if row[-1]=='bonafide']
groups = defaultdict(list)
for row in train:
    if row[-1]=='spoof':
        groups[(row[0],row[3])].append(row)
for key in sorted(groups):
    Random('group-42-'+str(key)).shuffle(groups[key])

def fixed_train(methods, name):
    chosen = train_real.copy()
    n = 150//len(methods)
    for speaker in train_ids:
        for attack in methods:
            chosen.extend(groups[(speaker,attack)][:n])
    Random(42).shuffle(chosen)
    assert len(chosen)==5580
    counts=Counter(row[0] for row in chosen if row[-1]=='spoof')
    assert set(counts.values())=={150} and len(counts)==20
    assert not any(row[3]=='A06' for row in chosen)
    save(name,chosen)
    return chosen

g3=['A01','A03','A05']
g5=['A01','A02','A03','A04','A05']
a=fixed_train(g3,'train_3.txt')
b=fixed_train(g5,'train_5.txt')
assert {r for r in a if r[-1]=='bonafide'} == {r for r in b if r[-1]=='bonafide'}
# 只使用同时有真实和伪造语音的开发说话人，分成五人和五人。两组模型用同一份验证清单。
spk = {r[0] for r in dev if r[-1]=='spoof'} & {r[0] for r in dev if r[-1]=='bonafide'}
assert len(spk)==10
v_ids = set(sorted(spk)[::2]); h_ids=spk-v_ids
v = [r for r in dev if r[0] in v_ids and r[3] in ['-']+g3]
h = [r for r in dev if r[0] in h_ids and r[3] in ['-','A06']]
assert not ({i[0] for i in v} & {i[0] for i in h})
assert not ({i[1] for i in v} & {i[1] for i in h})
assert set(r[3] for r in v)==set(g3)|{'-'} and set(r[3] for r in h)=={'-','A06'}
save('select_dev.txt',v)
save('holdout_dev_A06.txt',h)
info={}
for filename,rows in [('train_3',a),('train_5',b),('select_dev',v),('holdout_dev_A06',h)]:
    info[filename]={'total':len(rows),'speakers':len({r[0] for r in rows}), 'methods':Counter(r[3] for r in rows),'sha256':sha256((dest/(filename+'.txt')).read_bytes()).hexdigest()}
    print(filename,info[filename]['total'],info[filename]['speakers'],info[filename]['methods'])
for split in ['dev','eval']:
    trials=read_rows('*asv_protocols/*.'+split+'.gi.trl.txt')
    en={r.split()[0]:r.split()[1].split(',') for f in root.glob('*asv_protocols/*.'+split+'.*.trn.txt') for r in f.read_text().splitlines()}
    cm=read_rows('*cm_protocols/*.'+split+'.*')
    c={row[1]:row[3] for row in cm}
    assert all(r[0] in en and r[1] in c and (c[r[1]]==r[2] if r[3]=='spoof' else c[r[1]]=='-') for r in trials)
    assert not {item for sub in en.values() for item in sub}&set(c)
    assert len({r[:2] for r in trials})==len(trials)
    info['asv_'+split]={'trials':Counter(r[-1] for r in trials),'enrollment_counts':Counter(len(x) for x in en.values()),'enrolled':len(en)}
    print(info['asv_'+split])
(dest/'summary.json').write_text(json.dumps(info,indent=2))
