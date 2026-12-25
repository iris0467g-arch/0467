"""PyCharm: Run feature_space_ac.py. Frozen epoch 5, LA development data only."""
import csv
import json
import random
from datetime import datetime
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import torch
import yaml
from sklearn.decomposition import PCA
from sklearn.manifold import TSNE, trustworthiness
from sklearn.metrics import pairwise_distances
from threadpoolctl import threadpool_limits
import holdout_a06 as base

ROOT = Path("D:/Research/audio_deepfake_detection")
RUNS = ROOT / "baseline_runs"
A = RUNS / "holdout_A06_20261218_213743_969255"
C = RUNS / "weighted_BC_20261220_170448_957158" / "C"
TAGS = ["-","A01","A02","A03","A04","A05","A06"]
COLORS = ["#112b46","#56b4e9","#009e73","#a782c9","#e6ac19","#e76f51","#bd195c"]
SEED, N, K = 42, 40, 10


def save(path, rows):
    with path.open("w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def sample():
    if (A/"dev.txt").read_bytes() != (C.parent/"dev.txt").read_bytes():
        raise ValueError("A/C protocol mismatch")
    dev = [s.split() for s in (A/"dev.txt").read_text().splitlines()]
    speakers = sorted(set.intersection(*[{r[0] for r in dev if r[3]==t} for t in TAGS]))
    if len(speakers)!=10:
        raise ValueError("Expected 10 shared speakers")
    rng = random.Random(SEED)
    rows = []
    for sp in speakers:
        for t in TAGS:
            rows.extend(rng.sample([r for r in dev if r[0]==sp and r[3]==t], N))
    rng.shuffle(rows)
    return rows


def extract(folder, rows, name):
    for p in [base.CONFIG, base.PROJECT/"model.py"]:
        snap = A if name=="A" else C.parent
        if (snap/p.name).read_bytes()!=p.read_bytes():
            raise ValueError(f"Model version mismatch: {p}")
    cfg = yaml.safe_load(base.CONFIG.read_text(encoding="utf8"))["model"]
    net = base.RawNet(cfg,base.DEVICE).to(base.DEVICE)
    net.load_state_dict(torch.load(folder/"epoch_05.pth",map_location=base.DEVICE,weights_only=True))
    net.eval()
    with (folder/"dev_05.csv").open(encoding="utf-8-sig") as f:
        old = {r["id"]:float(r["real_score"]) for r in csv.DictReader(f)}
    feats, scores = [], []
    def capture(module, inputs):
        feats.append(inputs[0].detach().cpu().numpy().copy())
    hook = net.fc2_gru.register_forward_pre_hook(capture)
    try:
        with torch.inference_mode():
            for x,_ in base.batches(rows,"dev"):
                scores.extend(net(x,is_test=True)[:,1].cpu().tolist())
                if len(scores)%400==0:
                    print(name,"features",len(scores),"/",len(rows),flush=True)
    finally:
        hook.remove()
    z=np.concatenate(feats)
    error=float(np.max(np.abs(np.array(scores)-[old[r[1]] for r in rows])))
    print(name,"max score difference",error,flush=True)
    if z.shape!=(len(rows),1024) or not np.isfinite(z).all() or not np.isfinite(error) or error>1e-4:
        raise ValueError("Feature shape or score check failed")
    return z,np.array(scores),error


def diagnose(z, tags, speakers, name):
    # Original feature space. Real-vs-attack pools have equal counts per speaker.
    d=pairwise_distances(z.astype(float))
    same=speakers[:,None]==speakers[None,:]
    records=[]
    for t in TAGS[1:]:
        pool=(tags=="-")|(tags==t)
        q=np.flatnonzero(tags==t)
        dist=np.where(pool[None,:]&~same[q],d[q],np.inf)
        nn=np.argpartition(dist,K-1,axis=1)[:,:K]
        real_share=(tags[nn]=="-").mean(axis=1)
        # Speaker association among recordings of the same method, excluding self.
        block=d[np.ix_(q,q)]
        np.fill_diagonal(block,np.inf)
        neighbors=q[np.argpartition(block,K-1,axis=1)[:,:K]]
        sp_share=(speakers[neighbors]==speakers[q,None]).mean(axis=1)
        for sp in ["ALL",*np.unique(speakers)]:
            mask=np.ones(len(q),bool) if sp=="ALL" else speakers[q]==sp
            records.append(dict(model=name,attack=t,speaker=sp,n=int(mask.sum()),
                real_neighbor_pct=round(100*real_share[mask].mean(),3),
                same_speaker_pct=round(100*sp_share[mask].mean(),3)))
    return records


def plot(out, coords, labels, values, colors, title, filename):
    fig,axes=plt.subplots(2,2,figsize=(13,10))
    for i,name in enumerate(["A","C"]):
        for j,method in enumerate(["PCA","t-SNE"]):
            ax=axes[i,j]
            xy=coords[name,method]
            for v,color in zip(values,colors):
                pts=xy[labels==v]
                ax.scatter(*pts.T,s=8,color=color,alpha=.58,linewidths=0,
                           label="Real" if v=="-" else v)
            ax.set_title(f"{name}   /   {method}",loc="left",fontweight="bold")
            ax.set_xticks([])
            ax.set_yticks([])
            ax.set_aspect("equal",adjustable="datalim")
    fig.suptitle(title,fontsize=16)
    handles,names=axes[0,0].get_legend_handles_labels()
    fig.legend(handles,names,loc="lower center",ncol=min(7,len(values)),markerscale=2)
    fig.tight_layout(rect=(0,.09,1,.95))
    fig.savefig(out/filename,dpi=170)
    plt.close(fig)


def main():
    out=RUNS/datetime.now().strftime("feature_ac_%Y%m%d_%H%M%S_%f")
    out.mkdir()
    print("Results:",out,flush=True)
    if base.DEVICE!="cuda":
        raise RuntimeError("CUDA required. Use the Python 3.10 training interpreter.")
    rows=sample()
    ids,sp,tags=[np.array([r[i] for r in rows]) for i in (1,0,3)]
    save(out/"samples.csv",[dict(id=r[1],speaker=r[0],method=r[3]) for r in rows])
    coords,stats,quality={},[],[]
    for name,folder in [("A",A),("C",C)]:
        print(name,folder,"device",base.DEVICE,flush=True)
        z,scores,error=extract(folder,rows,name)
        np.savez_compressed(out/f"{name}_features.npz",features=z,ids=ids,scores=scores,
                            speakers=sp,tags=tags)
        stats.extend(diagnose(z,tags,sp,name))
        print(name,"PCA and t-SNE",flush=True)
        with threadpool_limits(limits=4):
            pca=PCA(n_components=50,svd_solver="randomized",random_state=SEED)
            x=pca.fit_transform(z.astype(float))
            coords[name,"PCA"]=x[:,:2]
            coords[name,"t-SNE"]=TSNE(perplexity=30,learning_rate="auto",init="pca",
                random_state=SEED,max_iter=1000).fit_transform(x)
            quality.append(dict(model=name,max_score_diff=error,
                pca2_variance=float(pca.explained_variance_ratio_[:2].sum()),
                pca50_variance=float(pca.explained_variance_ratio_.sum()),
                tsne_trust=float(trustworthiness(z,coords[name,"t-SNE"],n_neighbors=K))))
        np.savez(out/f"{name}_coords.npz",ids=ids,pca=coords[name,"PCA"],tsne=coords[name,"t-SNE"])
    save(out/"neighbors.csv",stats)
    summary=[r for r in stats if r["speaker"]=="ALL"]
    save(out/"summary.csv",summary)
    save(out/"quality.csv",quality)
    plot(out,coords,tags,TAGS,COLORS,"RawNet2  /  Real and spoofing methods","methods.png")
    plot(out,coords,sp,np.unique(sp),plt.get_cmap("tab10").colors,
         "RawNet2  /  Speaker IDs","speakers.png")
    for t in ["A05","A06"]:
        mask=(tags=="-")|(tags==t)
        plot(out,{k:v[mask] for k,v in coords.items()},tags[mask],["-",t],
             [COLORS[0],COLORS[TAGS.index(t)]],f"Real vs {t}  /  Same projections",f"real_vs_{t}.png")
    (out/"settings.json").write_text(json.dumps(dict(seed=SEED,epoch=5,k=K,n_per_cell=N,
        layer="fc2_gru input",A=str(A),C=str(C),distance="euclidean"),indent=2))
    print("Model  Attack  Real-neighbor %  Same-speaker %")
    for r in summary:
        print(r["model"],r["attack"],r["real_neighbor_pct"],r["same_speaker_pct"])
    print("Done.",out,flush=True)


if __name__=="__main__":
    main()
