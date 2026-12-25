"""Frozen A/C layer diagnostics. Run directly. No training."""
import csv
from datetime import datetime
import numpy as np
import torch
import yaml
import feature_space_ac as f
from feature_space_ac import base

PREV = f.RUNS / "feature_ac_20261221_183049_719698"
FOUR = {"LA_0070","LA_0071","LA_0073","LA_0076"}
LAYERS = ["block"+str(i) for i in range(6)] + ["gru_last","fc2_input"]


def extract(name, folder, rows):
    for path in (base.CONFIG, base.PROJECT/"model.py"):
        if ((f.A if name=="A" else f.C.parent)/path.name).read_bytes()!=path.read_bytes():
            raise ValueError("Model version changed")
    cfg = yaml.safe_load(base.CONFIG.read_text(encoding="utf8"))["model"]
    net = base.RawNet(cfg,base.DEVICE).to(base.DEVICE)
    net.load_state_dict(torch.load(folder/"epoch_05.pth",map_location=base.DEVICE,weights_only=True))
    net.eval()
    data = {key:[] for key in LAYERS}
    def capture(key):
        def hook(module, args, output):
            sd, mu = torch.std_mean(output,dim=-1,unbiased=False)
            data[key].append(torch.cat([mu,sd],dim=1).cpu().numpy())
        return hook
    hooks = [getattr(net,key).register_forward_hook(capture(key)) for key in LAYERS[:6]]
    for key,module in zip(LAYERS[6:],(net.fc1_gru,net.fc2_gru)):
        hooks.append(module.register_forward_pre_hook(
            lambda m,args,k=key: data[k].append(args[0].cpu().numpy().copy())))
    scores = []
    try:
        with torch.inference_mode():
            for x,_ in base.batches(rows,"dev"):
                scores.extend(net(x,is_test=True)[:,1].cpu().tolist())
                if len(scores)%400==0:
                    print(name,len(scores),"/",len(rows),flush=True)
    finally:
        for hook in hooks:
            hook.remove()
    z = {k:np.concatenate(v) for k,v in data.items()}
    with np.load(PREV/f"{name}_features.npz",allow_pickle=False) as old:
        np.testing.assert_array_equal(old["ids"],[r[1] for r in rows])
        np.testing.assert_allclose(scores,old["scores"],atol=1e-4,rtol=0)
        np.testing.assert_allclose(z["fc2_input"],old["features"],atol=1e-4,rtol=1e-5)
    return z


def main():
    rows = f.sample()
    tags = np.array([r[3] for r in rows])
    sp = np.array([r[0] for r in rows])
    with (PREV/"samples.csv").open(encoding="utf-8-sig") as file:
        if [(r["id"],r["speaker"],r["method"]) for r in csv.DictReader(file)] != [(r[1],r[0],r[3]) for r in rows]:
            raise ValueError("Sample mismatch")
    out = f.RUNS/("layers_ac_"+datetime.now().strftime("%Y%m%d_%H%M%S_%f"))
    out.mkdir()
    print("Results:",out,base.DEVICE,flush=True)
    records = []
    for name,folder in (("A",f.A),("C",f.C)):
        features = extract(name,folder,rows)
        for layer,z in features.items():
            if z.ndim!=2 or len(z)!=len(rows) or not np.isfinite(z).all():
                raise ValueError(layer)
            with f.threadpool_limits(limits=4):
                stats = f.diagnose(z,tags,sp,name)
            records.extend(dict(layer=layer,**r) for r in stats)
            print(name,layer,"A06 real %",next(r["real_neighbor_pct"] for r in stats
                  if r["attack"]=="A06" and r["speaker"]=="ALL"),flush=True)
        f.save(out/"neighbors.csv",records)
    summary = []
    print("Layer | A06 real-neighbor % A -> C | delta four | delta six (pp)")
    for layer in LAYERS:
        for t in f.TAGS[1:]:
            subset = {(r["model"],r["speaker"]):r for r in records if r["layer"]==layer and r["attack"]==t}
            for group,people in [("all",set(sp)),("four",FOUR),("six",set(sp)-FOUR)]:
                result = dict(layer=layer,attack=t,group=group)
                for metric in ("real_neighbor_pct","same_speaker_pct"):
                    a,c = [np.mean([subset[m,s][metric] for s in sorted(people)]) for m in "AC"]
                    result.update({metric+"_A":round(a,4),metric+"_C":round(c,4),metric+"_delta_pp":round(c-a,4)})
                summary.append(result)
            if t=="A06":
                total,four,six = summary[-3:]
                print(layer,total["real_neighbor_pct_A"],"->",total["real_neighbor_pct_C"],
                      four["real_neighbor_pct_delta_pp"],six["real_neighbor_pct_delta_pp"])
    f.save(out/"summary.csv",summary)
    print("Done.",out)


if __name__=="__main__":
    main()
