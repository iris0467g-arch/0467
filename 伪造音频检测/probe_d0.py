
"""D0: frozen epoch-5 A/C probes, development diagnostics only."""
import csv
import shutil
import warnings
from datetime import datetime
from pathlib import Path

import numpy as np
import torch
import yaml
from sklearn.exceptions import ConvergenceWarning
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from threadpoolctl import threadpool_limits
import feature_space_ac as f
from feature_space_ac import base


def protocol(split):
    path = f.A / (split+".txt")
    if path.read_bytes() != (f.C.parent/path.name).read_bytes():
        raise ValueError("Protocol mismatch")
    rows = [line.split() for line in path.read_text().splitlines() if line.strip()]
    expected = (21580,2580,0) if split=="train" else (24844,2548,3716)
    tags = [r[3] for r in rows]
    if (len(rows),tags.count("-"),tags.count("A06")) != expected or len(set(r[1] for r in rows))!=len(rows):
        raise ValueError(split)
    for r in rows:
        if r[3] not in f.TAGS or r[4] != ("bonafide" if r[3]=="-" else "spoof"):
            raise ValueError(r)
    return rows


def extract(net,rows,split,name):
    blocks,hidden,scores = [],[],[]
    def block_hook(module,args,output):
        std,mean = torch.std_mean(output,dim=-1,unbiased=False)
        blocks.append(torch.cat((mean,std),dim=1).cpu().numpy())
    def gru_hook(module,args):
        hidden.append(args[0].cpu().numpy().copy())
    hooks = [net.block5.register_forward_hook(block_hook),
             net.fc1_gru.register_forward_pre_hook(gru_hook)]
    try:
        with torch.inference_mode():
            for x,_ in base.batches(rows,split):
                scores.extend(net(x,is_test=True)[:,1].cpu().tolist())
                if len(scores)%1000==0 or len(scores)==len(rows):
                    print(name,split,len(scores),"/",len(rows),flush=True)
    finally:
        for hook in hooks:
            hook.remove()
    arrays = np.vstack(blocks),np.vstack(hidden),np.asarray(scores)
    if any(len(x)!=len(rows) or not np.isfinite(x).all() for x in arrays):
        raise ValueError("Invalid features")
    return arrays


def evaluate(name,kind,s,tags):
    real = s[tags=="-"]
    threshold = np.sort(real)[49]
    known = s[(tags!="-") & (tags!="A06")]
    held = s[tags=="A06"]
    return dict(model=name,head=kind,known_EER=100*base.compute_eer(real,known)[0],
                A06_EER=100*base.compute_eer(real,held)[0],FAR50=100*np.mean(held>threshold),
                rejected_real=int(sum(real<=threshold)),accepted_A06=int(sum(held>threshold)),
                threshold=float(threshold))


def main():
    if base.DEVICE!="cuda":
        raise RuntimeError("Use the CUDA Python 3.10 interpreter")
    train,dev = protocol("train"),protocol("dev")
    if {r[1] for r in train} & {r[1] for r in dev}:
        raise ValueError("Split overlap")
    for snap in [f.A,f.C.parent]:
        for p in [base.CONFIG,base.PROJECT/"model.py"]:
            if p.read_bytes()!=(snap/p.name).read_bytes():
                raise ValueError(p)
    out = f.RUNS/datetime.now().strftime("probe_d0_%Y%m%d_%H%M%S_%f")
    out.mkdir()
    shutil.copy2(Path(__file__),out)
    print("Results:",out,flush=True)
    y = np.array([r[3]=="-" for r in train],dtype=int)
    tags = np.array([r[3] for r in dev])
    summary = []
    for name,folder in [("A",f.A),("C",f.C)]:
        cfg = yaml.safe_load(base.CONFIG.read_text(encoding="utf8"))["model"]
        net = base.RawNet(cfg,base.DEVICE).to(base.DEVICE)
        net.load_state_dict(torch.load(folder/"epoch_05.pth",map_location=base.DEVICE,weights_only=True))
        net.eval().requires_grad_(False)
        b,g,_ = extract(net,train,"train",name)
        bd,gd,orig = extract(net,dev,"dev",name)
        del net
        with (folder/"dev_05.csv").open(encoding="utf-8-sig") as stream:
            old = {r["id"]:float(r["real_score"]) for r in csv.DictReader(stream)}
        error = np.max(np.abs(orig-[old[r[1]] for r in dev]))
        print(name,"max score difference",error,flush=True)
        if not np.isfinite(error) or error>1e-4:
            raise ValueError("Checkpoint scores mismatch")
        for tr,te in [(b,bd),(g,gd)]:
            scaler = StandardScaler(copy=False).fit(tr)
            tr[:] = scaler.transform(tr)
            te[:] = scaler.transform(te)
        scores = {"original":orig}
        for kind in ["block5","gru","fusion"]:
            if kind=="fusion":
                x,xd = np.hstack((b,g)),np.hstack((bd,gd))
            else:
                x,xd = (b,bd) if kind=="block5" else (g,gd)
            clf = LogisticRegression(C=1.0,class_weight="balanced",solver="lbfgs",max_iter=3000)
            clf.fit(x,y)
            scores[kind] = clf.decision_function(xd)
            del x,xd
        f.save(out/(name+"_scores.csv"),[dict(id=r[1],speaker=r[0],attack=r[3],
               **{key:val[i] for key,val in scores.items()}) for i,r in enumerate(dev)])
        for kind,s in scores.items():
            summary.append(evaluate(name,kind,s,tags))
        f.save(out/"summary.csv",summary)
    print("Model Head | known_EER A06_EER FAR50 (%) | rejected_real accepted_A06")
    for r in summary:
        print(r["model"],r["head"],*(round(r[k],4) for k in
              ["known_EER","A06_EER","FAR50","rejected_real","accepted_A06"]))
    print("Done.",out)


if __name__=="__main__":
    warnings.simplefilter("error",ConvergenceWarning)
    with threadpool_limits(limits=4,user_api="blas"):
        main()
