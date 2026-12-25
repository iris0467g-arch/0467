from select_epochs import runs, read,write,compute_eer,base,out,sha
import numpy as np
import json
selected=json.loads((out/'manifest.json').read_text())
cm_compare=[];joint_compare=[]
for condition,folder in [('main',base/'joint_epoch5'),('sensitivity',out)]:
    checks=read(folder/'cm_check.csv')
    for model,root in runs.items():
        ep=5 if condition=='main' else selected[model]['epoch']
        f=root/'dev_05.csv' if condition=='main' else out/(model+'.csv')
        data=read(f)
        if condition=='main':
            assert sha(f)==json.loads((folder/'sources.json').read_text())['runs'][model]['hashes']['dev_05.csv']
        orig=read(root/f'dev_{ep:02d}.csv')
        assert data[:len(orig)]==orig
        tags=np.array([r['method'] for r in data])
        scores=np.array([float(r['real_score']) for r in data])
        real=scores[tags=='-']
        known=scores[(tags!='-')&(tags!='A06')]
        held=scores[tags=='A06']
        e,th=compute_eer(real,known)
        a=compute_eer(real,held)[0]
        row=dict(condition=condition,model=model,epoch=ep,known_eer=100*e,A06_eer=100*a,all_eer=100*compute_eer(real,scores[tags!='-'])[0])
        for rule in ['cm_eer','cm50']:
            chk=next(r for r in checks if r['model']==model and r['rule']==rule)
            cut=float(chk['cm_gt'])
            assert cut==(th if rule=='cm_eer' else np.sort(real)[49])
            assert int(chk['a06_accepted'])==(held>cut).sum()
            row[rule+'_real_reject']=int((real<=cut).sum())
            row[rule+'_A06_count']=int((held>cut).sum())
            row[rule+'_A06_pct']=100*(held>cut).mean()
        cm_compare.append(row)
        print(model,ep,np.round(list(row.values())[3:],4))
        for r in read(folder/'summary.csv'):
            if r['model']==model:
                joint_compare.append(dict(condition=condition,epoch=ep,**r))
write('cm_comparison.csv',cm_compare)
write('joint_comparison.csv',joint_compare)
