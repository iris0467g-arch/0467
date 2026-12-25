"""Run directly in PyCharm. Development checkpoint sensitivity only, no training."""
import csv
import sys
from datetime import datetime
from pathlib import Path

import numpy as np

ROOT = Path("D:/Research/audio_deepfake_detection")
sys.path.insert(0, str(ROOT / "pilot_selection"))
from cm_rule import RUNS, read, compute_eer, source
from speaker_eval import evaluate

BC = ROOT / "baseline_runs/weighted_BC_20261220_170448_957158"
GROUPS = {"A": RUNS["holdout"], "B": BC/"B", "C": BC/"C"}


def write(path, rows):
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=rows[0])
        w.writeheader()
        w.writerows(rows)


def choose():
    dev = [s.split() for s in (BC/"dev.txt").read_text().splitlines()]
    known = [(r[1],r[3],r[4]) for r in dev if r[3]!="A06"]
    assert len(known)==21128 and len(dev)==24844
    assert (BC/"train.txt").read_text()==(GROUPS["A"]/"train.txt").read_text()
    selected, grid = {}, []
    for g, folder in GROUPS.items():
        vals = []
        for ep in range(1,6):
            rows = [r for r in read(folder/f"dev_{ep:02}.csv") if r["method"]!="A06"]
            assert [(r["id"],r["method"],r["label"]) for r in rows]==known
            x = np.array([float(r["real_score"]) for r in rows])
            real = np.array([r["method"]=="-" for r in rows])
            assert np.isfinite(x).all() and real.sum()==2548
            vals.append(float(100*compute_eer(x[real],x[~real])[0]))
        best = int(np.argmin(vals))+1
        selected[g] = best
        assert (folder/f"epoch_{best:02}.pth").is_file()
        grid.extend(dict(group=g,epoch=i,known_eer_pct=v,selected=int(i==best))
                    for i,v in enumerate(vals,1))
        print(g, "known EER (%)", np.round(vals,5), "selected epoch", best, flush=True)
    return dev, selected, grid


def complete(g, ep, dev, out):
    folder = GROUPS[g]
    if ep==5:
        return folder/"dev_05.csv"
    rows = read(folder/f"dev_{ep:02}.csv")
    byid = {r[1]:r for r in dev}
    missing = [r for r in dev if r[3]=="A06"]
    assert len(rows)==21128 and len(missing)==3716
    cache = source("holdout",ep)
    if g=="A" and cache.exists():
        saved = read(cache)
        original = {r["id"]:float(r["real_score"]) for r in rows}
        assert {r["id"]:float(r["real_score"]) for r in saved if r["method"]!="A06"}==original
        print("A using existing scores:",cache,flush=True)
        return cache

    import torch
    import yaml
    import holdout_a06 as base
    for file in (base.CONFIG, base.PROJECT/"model.py"):
        assert file.read_bytes()==(BC/file.name).read_bytes()
    cfg = yaml.safe_load((BC/base.CONFIG.name).read_text(encoding="utf8"))
    net = base.RawNet(cfg["model"],base.DEVICE).to(base.DEVICE)
    net.load_state_dict(torch.load(folder/f"epoch_{ep:02}.pth",map_location=base.DEVICE,weights_only=True))
    net.eval()
    print(g,"device",base.DEVICE,flush=True)

    @torch.inference_mode()
    def predict(items):
        scores = []
        for x,_ in base.batches(items,"dev"):
            scores.extend(net(x,is_test=True)[:,1].cpu().tolist())
            if len(scores)%400==0 or len(scores)==len(items):
                print(g,"scoring",len(scores),"/",len(items),flush=True)
        assert len(scores)==len(items) and np.isfinite(scores).all()
        return scores

    check = [r for i in range(0,len(rows),2000) for r in rows[i:i+4]]
    pred = predict([byid[r["id"]] for r in check])
    err = np.max(np.abs(np.array(pred)-[float(r["real_score"]) for r in check]))
    print(g,"max check error",err,flush=True)
    if err>1e-5:
        raise RuntimeError("Checkpoint verification failed")
    for r,v in zip(missing,predict(missing),strict=True):
        rows.append(dict(id=r[1],method=r[3],label=r[4],real_score=v))
    path = out/f"{g}_epoch_{ep:02}.csv"
    write(path,rows)
    return path


def main():
    dev, selected, grid = choose()
    out = ROOT/"baseline_runs"/datetime.now().strftime("weighted_selection_%Y%m%d_%H%M%S_%f")
    out.mkdir()
    print("Results:",out,flush=True)
    write(out/"selection.csv",grid)
    results = []
    for mode in ("fixed","selected"):
        for g,folder in GROUPS.items():
            ep = 5 if mode=="fixed" else selected[g]
            path = complete(g,ep,dev,out)
            r = evaluate(path)
            assert abs(r["known_eer"]-next(x["known_eer_pct"] for x in grid
                       if x["group"]==g and x["epoch"]==ep))<1e-6
            results.append(dict(mode=mode,group=g,epoch=ep,**r))
            write(out/"comparison.csv",results)
    lines = ["group epoch | known EER | A06 EER | FAR50 | speaker FAR | speaker FRR (all %)"]
    for r in results:
        lines.append(f"{r['mode']} {r['group']} {r['epoch']}  "+"  ".join(
            f"{r[k]:.4f}" for k in ("known_eer","eer","far50","far","frr")))
    lines.append("Done. Development sensitivity analysis only.")
    (out/"summary.txt").write_text("\n".join(lines),encoding="utf8")
    print("\n".join(lines),flush=True)


if __name__=="__main__":
    main()
