"""D0.4. Descriptive pooled out-of-fold operating points. No fitting."""
import csv
import shutil
from pathlib import Path
from datetime import datetime
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

RUNS = Path("D:/Research/audio_deepfake_detection/baseline_runs")
SRC = RUNS/"fusion_d03_20261221_200229_350405"
HEADS = ["block5","gru","mean_z","constant","adaptive"]
COUNTS = [3,13,25,50,76,127,255]
COLORS = ["#63758b","#b4953b","#009e87","#3255ae","#bc3155"]

def read(path):
    with path.open(encoding="utf-8-sig",newline="") as stream:
        return list(csv.DictReader(stream))

def save(path,rows):
    with path.open("w",encoding="utf-8-sig",newline="") as stream:
        writer=csv.DictWriter(stream,fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)

def main():
    ref={(r["model"],r["head"]):int(r["hits"]) for r in read(SRC/"summary.csv")}
    out=RUNS/datetime.now().strftime("fusion_d04_%Y%m%d_%H%M%S_%f")
    out.mkdir()
    shutil.copy2(Path(__file__),out)
    print("Results:",out)
    points,pairs,weights=[],[],[]
    fig,axes=plt.subplots(2,2,figsize=(13,8),layout="constrained")
    for row,model in enumerate(("A","C")):
        data=read(SRC/f"{model}_scores.csv")
        keys=[(r["id"],r["speaker"],r["attack"],r["fold"]) for r in data]
        if row==0:
            first=keys
        if first!=keys or len(keys)!=24844 or len(set(k[0] for k in keys))!=24844:
            raise ValueError("Sample mismatch")
        tags=np.array([k[2] for k in keys])
        folds=np.array([k[3] for k in keys])
        real=tags=="-"
        held=tags=="A06"
        known=np.isin(tags,["A01","A02","A03","A04","A05"])
        if (real.sum(),held.sum(),known.sum())!=(2548,3716,18580):
            raise ValueError("Class counts")
        x={key:np.array([float(r[key]) for r in data]) for key in
           HEADS+["constant_block_weight","adaptive_block_weight"]}
        if not all(np.isfinite(v).all() for v in x.values()):
            raise ValueError("Nonfinite input")
        w=x["adaptive_block_weight"]
        for head in ("constant","adaptive"):
            a=x[head+"_block_weight"]
            if a.min()<0 or a.max()>1:
                raise ValueError(head)
            np.testing.assert_allclose(x[head],a*x["block5"]+(1-a)*x["gru"],atol=1e-8)
        print(model,"FR_count FRR% | A06 miss %:",*HEADS,"| gained lost net vs constant")
        curves={h:[] for h in HEADS}
        for n in COUNTS:
            reject={}
            for h in HEADS:
                threshold=np.sort(x[h][real])[n-1]
                r=x[h]<=threshold
                reject[h]=r
                if r[real].sum()!=n:
                    raise ValueError(f"Tied scores: {model} {h} {n}")
                hits=int(r[held].sum())
                if n==50 and hits!=ref[model,h]:
                    raise ValueError("D0.3 mismatch")
                miss=100*(1-hits/held.sum())
                curves[h].append(miss)
                points.append(dict(model=model,head=h,FR_count=n,FRR_pct=100*n/real.sum(),
                    threshold=threshold,hits=hits,A06_miss_pct=miss,known_miss_pct=100*(~r[known]).mean()))
            ar=reject["adaptive"]
            for h in HEADS[:-1]:
                gained=held&ar&~reject[h]
                lost=held&~ar&reject[h]
                gain,loss=int(gained.sum()),int(lost.sum())
                pairs.append(dict(model=model,FR_count=n,reference=h,gained=gain,lost=loss,
                    net=gain-loss,real_rejections_swapped=int(sum(real&ar&~reject[h]))))
                if h=="constant":
                    changes=(gain,loss,gain-loss)
                    if n==50:
                        special={"gained_vs_constant_50":gained,"lost_vs_constant_50":lost}
            print(n,round(100*n/real.sum(),3),*[round(curves[h][-1],3) for h in HEADS],
                  "|",*changes)
        left,right=axes[row]
        for h,color in zip(HEADS,COLORS):
            left.plot(100*np.array(COUNTS)/real.sum(),curves[h],marker="o",ms=4,label=h,color=color)
        left.set(xscale="log",xlabel="Actual genuine rejection rate (%)",ylabel="A06 miss rate (%)",
                 title=f"{model}   |   Matched rejection counts")
        left.set_xticks(100*np.array(COUNTS)/real.sum(),[f"{100*n/real.sum():.2f}" for n in COUNTS])
        left.grid(alpha=.2)
        left.legend(fontsize=8,ncol=2)
        groups={"real":real,"known":known,"A06":held,**special}
        groups.update({f"A06_fold_{i}":held&(folds==str(i)) for i in range(5)})
        print(model,"Block5 weight: group n mean p10 median p90")
        for name,mask in groups.items():
            z=w[mask]
            if not z.size:
                continue
            p10,median,p90=np.percentile(z,[10,50,90])
            weights.append(dict(model=model,group=name,n=len(z),mean=z.mean(),p10=p10,median=median,
                p90=p90,block_majority_pct=100*(z>.5).mean(),constant_mean=x["constant_block_weight"][mask].mean()))
            if name in ("real","known","A06"):
                print(name,len(z),*(round(v,4) for v in (z.mean(),p10,median,p90)))
                right.hist(z,bins=np.linspace(0,1,31),weights=np.full(len(z),100/len(z)),
                           histtype="step",linewidth=2,label=name)
        right.axvline(.5,color="gray",ls=":",lw=1)
        right.set(xlabel="Adaptive Block5 weight",ylabel="Within-group share per bin (%)",
                  title=f"{model}   |   Weight distribution",xlim=(0,1))
        right.legend()
    save(out/"operating_points.csv",points)
    save(out/"paired_changes.csv",pairs)
    save(out/"weights.csv",weights)
    fig.savefig(out/"diagnostics.png",dpi=180)
    plt.close(fig)
    print("Done.",out)

if __name__=="__main__":
    main()

