"""D0.3: speaker-cross-fitted score fusion. Development exploration only."""
import csv
import shutil
import sys
from datetime import datetime
from pathlib import Path
import numpy as np
from scipy.optimize import minimize
from scipy.special import expit
from threadpoolctl import threadpool_limits

RUNS = Path("D:/Research/audio_deepfake_detection/baseline_runs")
SRC = RUNS / "probe_d0_20261221_184636_133624"
sys.path.insert(0, str(RUNS/"holdout_A06_20261218_213743_969255"))
from eval_metrics import compute_eer

def save(path, rows):
    with path.open("w",encoding="utf-8-sig",newline="") as stream:
        w = csv.DictWriter(stream,fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)

def load(model):
    with (SRC/f"{model}_scores.csv").open(encoding="utf-8-sig",newline="") as stream:
        rows = list(csv.DictReader(stream))
    keys = [(r["id"],r["speaker"],r["attack"]) for r in rows]
    x = np.array([[float(r["block5"]),float(r["gru"])] for r in rows])
    if len(keys)!=24844 or len(set(k[0] for k in keys))!=24844 or not np.isfinite(x).all():
        raise ValueError("Invalid D0 scores")
    return keys,x

def design(z, adaptive):
    b,g = z.T
    one = np.ones(len(z))
    if not adaptive:
        return one[:,None]
    return np.column_stack((one,np.tanh((b+g)/4),np.tanh((b-g)/2),np.tanh(abs(b-g)/2)))

def fit(z,y,adaptive):
    # Balanced logistic loss on the mixed score. Positive slope and intercept
    # are nuisance calibration terms used only during fitting.
    h = design(z,adaptive)
    b,g = z.T
    weights = np.where(y,0.5/y.sum(),0.5/(~y).sum())
    def loss(p):
        a = expit(h@p[:-2])
        mixed = g+a*(b-g)
        logit = p[-2]*mixed+p[-1]
        err = weights*(expit(logit)-y)
        value = weights@(np.logaddexp(0,logit)-y*logit)
        grad = np.r_[h.T@(err*p[-2]*(b-g)*a*(1-a)),err@mixed,err.sum()]
        return value+0.0005*(p@p),grad+0.001*p
    result = minimize(loss,np.r_[np.zeros(h.shape[1]),1.,0.],jac=True,
        method="L-BFGS-B",bounds=[(None,None)]*h.shape[1]+[(0.01,None),(None,None)],
        options={"maxiter":1000,"ftol":1e-12})
    if not result.success or not np.isfinite(result.x).all():
        raise RuntimeError(result.message)
    return result.x[:-2]

def main():
    keys,xa = load("A")
    other,xc = load("C")
    if keys!=other:
        raise ValueError("A/C sample mismatch")
    sp = np.array([k[1] for k in keys])
    tags = np.array([k[2] for k in keys])
    real,held = tags=="-",tags=="A06"
    known = np.isin(tags,["A01","A02","A03","A04","A05"])
    if (real.sum(),known.sum(),held.sum())!=(2548,18580,3716):
        raise ValueError("Protocol mismatch")
    active = sorted(set(sp[known]))
    others = sorted(set(sp[real])-set(active))
    if len(active)!=10 or len(others)!=10 or not set(sp)<=set(sp[real]):
        raise ValueError("Unexpected speaker split")
    fold = np.array([(active+others).index(s)%5 for s in sp])
    out = RUNS/datetime.now().strftime("fusion_d03_%Y%m%d_%H%M%S_%f")
    out.mkdir()
    shutil.copy2(Path(__file__),out)
    print("Results:",out,flush=True)
    summary,details,params = [],[],[]
    for model,x in [("A",xa),("C",xc)]:
        scores = {k:np.full(len(x),np.nan) for k in ("block5","gru","mean_z","constant","adaptive")}
        alpha = {k:np.full(len(x),np.nan) for k in ("constant","adaptive")}
        for i in range(5):
            test = fold==i
            train = (~test)&(real|known)
            if set(sp[test])&set(sp[train]) or held[train].any():
                raise ValueError("Leakage")
            ref = x[train&real]
            mu,sd = ref.mean(0),ref.std(0)
            if (sd<=0).any():
                raise ValueError("Bad scales")
            tr,te = (x[train]-mu)/sd,(x[test]-mu)/sd
            b,g = te.T
            scores["block5"][test] = b
            scores["gru"][test] = g
            scores["mean_z"][test] = (b+g)/2
            for name in alpha:
                adaptive = name=="adaptive"
                p = fit(tr,real[train],adaptive)
                a = expit(design(te,adaptive)@p)
                alpha[name][test] = a
                scores[name][test] = a*b+(1-a)*g
                params.append(dict(model=model,fold=i,head=name,test_speakers=" ".join(sorted(set(sp[test]))),
                    mean_b=mu[0],mean_g=mu[1],sd_b=sd[0],sd_g=sd[1],coef=" ".join(map(str,p))))
        for name,s in scores.items():
            if not np.isfinite(s).all():
                raise ValueError(name)
            # Pooled descriptive operating point, not a deployment threshold.
            threshold = np.sort(s[real])[49]
            reject = s<=threshold
            if reject[real].sum()!=50:
                raise ValueError("Tie at FR50")
            hits = int(reject[held].sum())
            summary.append(dict(model=model,head=name,known_EER=100*compute_eer(s[real],s[known])[0],
                A06_EER=100*compute_eer(s[real],s[held])[0],FAR50=100*(1-hits/held.sum()),
                hits=hits,rejected_real=50,threshold=threshold))
            for person in sorted(set(sp)):
                mask = sp==person
                details.append(dict(model=model,head=name,speaker=person,n_A06=int(sum(mask&held)),
                    hits=int(sum(mask&held&reject)),false_rejects=int(sum(mask&real&reject))))
        save(out/f"{model}_scores.csv",[dict(id=k[0],speaker=k[1],attack=k[2],fold=fold[j],
            **{h:v[j] for h,v in scores.items()},**{h+"_block_weight":v[j] for h,v in alpha.items()})
            for j,k in enumerate(keys)])
    save(out/"summary.csv",summary)
    save(out/"speakers.csv",details)
    save(out/"parameters.csv",params)
    print("Model head | known_EER A06_EER FAR50 (%) hits")
    for r in summary:
        print(r["model"],r["head"],*(round(r[k],4) for k in ("known_EER","A06_EER","FAR50","hits")))
    print("Done.",out)

if __name__=="__main__":
    with threadpool_limits(limits=2):
        main()
