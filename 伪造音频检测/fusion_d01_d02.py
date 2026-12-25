"""D0.1 / D0.2: paired development diagnostics on saved D0 scores only."""
import csv
import shutil
import sys
from datetime import datetime
from pathlib import Path
import numpy as np

RUNS = Path("D:/Research/audio_deepfake_detection/baseline_runs")
SRC = RUNS / "probe_d0_20261221_184636_133624"
sys.path.insert(0, str(RUNS / "holdout_A06_20261218_213743_969255"))
from eval_metrics import compute_eer

HEADS = ("original", "block5", "gru", "fusion")


def read(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def save(path, rows):
    with path.open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def main():
    previous = {(r["model"], r["head"]):r for r in read(SRC/"summary.csv")}
    out = RUNS / datetime.now().strftime("fusion_d01_d02_%Y%m%d_%H%M%S_%f")
    out.mkdir()
    shutil.copy2(Path(__file__), out)
    summary, overlap, per_sp = [], [], []
    print("Results:", out)
    for model in ("A", "C"):
        rows = read(SRC/f"{model}_scores.csv")
        keys = [(r["id"],r["speaker"],r["attack"]) for r in rows]
        if model == "A":
            reference = keys
        if keys != reference or len(keys)!=24844 or len(set(k[0] for k in keys))!=24844:
            raise ValueError("D0 row mismatch or duplicate IDs")
        sp = np.array([k[1] for k in keys])
        tags = np.array([k[2] for k in keys])
        real, held = tags=="-", tags=="A06"
        seen = np.isin(tags,["A01","A02","A03","A04","A05"])
        if (real.sum(),seen.sum(),held.sum()) != (2548,18580,3716):
            raise ValueError("Unexpected class counts")
        scores = {h:np.array([float(r[h]) for r in rows]) for h in HEADS}
        # Higher = more genuine. Fixed rules, no search over held-out scores.
        def standardize(x):
            scale = x[real].std()
            if not np.isfinite(scale) or scale<=0:
                raise ValueError("Invalid calibration scale")
            return (x-x[real].mean())/scale
        b,g = (standardize(scores[h]) for h in ("block5","gru"))
        scores["mean_z"] = (b+g)/2
        scores["min_z"] = np.minimum(b,g)
        reject = {}
        for head,x in scores.items():
            if not np.isfinite(x).all():
                raise ValueError(head)
            threshold = np.sort(x[real])[49]
            reject[head] = x<=threshold
            if reject[head][real].sum()!=50:
                raise ValueError(f"{model} {head}: ties at FR50")
            hits = int(reject[head][held].sum())
            result = dict(model=model,head=head,
                known_EER=100*compute_eer(x[real],x[seen])[0],
                A06_EER=100*compute_eer(x[real],x[held])[0],
                FAR50=100*(1-hits/held.sum()),hits=hits,rejected_real=50,threshold=threshold)
            if head in HEADS:
                for key in ("known_EER","A06_EER","FAR50"):
                    if abs(result[key]-float(previous[model,head][key]))>1e-6:
                        raise ValueError(f"D0 mismatch: {model} {head} {key}")
            summary.append(result)
        rb,rg = reject["block5"],reject["gru"]
        for subset,mask in [("A06",held),("real",real),("known",seen)]:
            for who in ["ALL",*sorted(set(sp[mask]))]:
                m = mask if who=="ALL" else mask & (sp==who)
                overlap.append(dict(model=model,subset=subset,speaker=who,n=int(m.sum()),
                    both=int((m&rb&rg).sum()),block_only=int((m&rb&~rg).sum()),
                    gru_only=int((m&~rb&rg).sum()),neither=int((m&~rb&~rg).sum()),
                    union=int((m&(rb|rg)).sum())))
        for who in sorted(set(sp)):
            for head,r in reject.items():
                per_sp.append(dict(model=model,speaker=who,head=head,
                    n_A06=int((held&(sp==who)).sum()),hits=int((held&(sp==who)&r).sum()),
                    n_real=int((real&(sp==who)).sum()),false_rejects=int((real&(sp==who)&r).sum())))
        save(out/f"{model}_paired.csv",[
            dict(id=k[0],speaker=k[1],attack=k[2],mean_z=scores["mean_z"][i],
                 min_z=scores["min_z"][i],**{h+"_reject":int(v[i]) for h,v in reject.items()})
            for i,k in enumerate(keys)])
    save(out/"overlap.csv",overlap)
    save(out/"summary.csv",summary)
    save(out/"speakers.csv",per_sp)
    print("D0.1 rejected: model subset both block_only gru_only neither union")
    for r in overlap:
        if r["speaker"]=="ALL":
            print(*(r[k] for k in ("model","subset","both","block_only","gru_only","neither","union")))
    print("D0.2 model head known_EER A06_EER FAR50 (%) hits | 50 real rejected")
    for r in summary:
        print(r["model"],r["head"],*(round(r[k],4) for k in ("known_EER","A06_EER","FAR50","hits")))
    print("Done.",out)


if __name__=="__main__":
    main()
