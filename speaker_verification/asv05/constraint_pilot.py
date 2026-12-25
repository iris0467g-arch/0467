"""Development-only paired comparison. Run after joint_epoch5 and selection_224."""
from pathlib import Path
import csv
import numpy as np

root = Path(__file__).resolve().parent
out = root / 'constraint_pilot'
out.mkdir(exist_ok=True)

def read(path):
    with path.open(encoding='utf-8-sig') as stream:
        return list(csv.DictReader(stream))

def save(name, rows):
    with (out / name).open('w', encoding='utf-8-sig', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)

rows = read(root / 'dev_scores.csv')
sv = np.array([r['local'] for r in rows], dtype=np.float32)
group = np.array([r['attack'] if r['label']=='spoof' else r['label'] for r in rows])
target = group == 'target'
other = group == 'nontarget'
known = ['A0'+str(i) for i in range(1,6)]
rates = {r['group']:r for r in read(root / 'local_rates.csv')}
budget = int(rates['target']['n']) - int(rates['target']['accepted'])
limit = int(rates['nontarget']['accepted'])
keep = target.sum() - budget
summary, candidates, tradeoff = [], [], []
for batch, epochs in [('joint_epoch5', [5,5,5]), ('selection_224',[2,2,4])]:
    for model, epoch, folder in zip(['full','holdout','control'], epochs,
          ['full_20261218_192605_171039','holdout_A06_20261218_213743_969255','control_6_20261219_142706_542896']):
        source = (root / batch / (model+'.csv') if batch=='selection_224'
                  else root.parent / 'baseline_runs' / folder / 'dev_05.csv')
        mapping = {r['id']:float(r['real_score']) for r in read(source)}
        cm = np.array([mapping[r['audio']] for r in rows])
        options = []
        # Any feasible pair can be tightened to these target-score boundaries
        # without losing the required target accepts or increasing false accepts.
        for s in np.unique(np.sort(sv[target])[:budget+1]):
            c = np.sort(cm[target & (sv>=s)])[-keep]
            yes = (sv>=s) & (cm>=c)
            counts = {g:int((yes & (group==g)).sum()) for g in known}
            r = dict(batch=batch,model=model,epoch=epoch,sv=float(s),cm=float(c),
                     reject=int((target & ~yes).sum()),nt=int((other & yes).sum()),
                     **counts, pooled=sum(counts.values()), worst=max(counts.values()))
            options.append(r)
        candidates.extend(options)
        feasible = [r for r in options if r['nt']<=limit and r['reject']<=budget]
        # Five groups have identical denominators. A06 is scored only after selection.
        strategies = {
            'original': (options, lambda r:(abs(r['reject']-budget),r['nt']*18580+r['pooled']*5768)),
            'cap_mean': (feasible, lambda r:(r['pooled'],r['nt'])),
            'cap_worst': (feasible, lambda r:(r['worst'],r['pooled'],r['nt'])),
        }
        for rule, (pool, objective) in strategies.items():
            if not pool:
                continue
            best = min(pool,key=lambda r:(*objective(r),-r['sv'],-r['cm']))
            accepted = (sv>=np.float32(best['sv'])) & (cm>=best['cm'])
            six = int((accepted & (group=='A06')).sum())
            total = best['pooled']+six
            result = dict(rule=rule,choices=len(pool),**best,A06=six,spoof=total,spoof_pct=100*total/22296)
            summary.append(result)
            print(batch,model,rule,len(pool),best['reject'],best['nt'],best['worst'],six,total,round(result['spoof_pct'],2))
        for extra in range(6):
            required = keep-extra
            pool = []
            for s in np.unique(np.sort(sv[target])[:budget+extra+1]):
                c = np.sort(cm[target & (sv>=s)])[-required]
                yes = (sv>=s) & (cm>=c)
                nt = int((yes & other).sum())
                if nt>limit:
                    continue
                counts = [int((yes & (group==g)).sum()) for g in known]
                pool.append(dict(batch=batch,model=model,epoch=epoch,budget=budget+extra,
                                 reject=int((target & ~yes).sum()),nt=nt,sv=float(s),cm=float(c),
                                 worst=max(counts), pooled=sum(counts)))
            if pool:
                r=min(pool,key=lambda x:(x['worst'],x['pooled'],x['nt'],-x['sv'],-x['cm']))
                six=int(((sv>=np.float32(r['sv'])) & (cm>=r['cm']) & (group=='A06')).sum())
                tradeoff.append(dict(**r,A06=six,spoof=r['pooled']+six,spoof_pct=100*(r['pooled']+six)/22296))
save('tradeoff.csv',tradeoff)
save('summary.csv',summary)
save('thresholds.csv',candidates)
