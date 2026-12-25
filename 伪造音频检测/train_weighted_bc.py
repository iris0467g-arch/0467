"""PyCharm 直接运行，顺序训练 B 和 C。--check 仅作两轮小样本检查。"""
import argparse
import csv
import hashlib
import json
import random
import shutil
import sys
import time
import traceback
from datetime import datetime
from pathlib import Path

import numpy as np
import torch
import yaml
import holdout_a06 as base

ROOT = Path("D:/Research/audio_deepfake_detection")
RUNS = ROOT / "baseline_runs"
A = RUNS / "holdout_A06_20261218_213743_969255"
WEIGHTS = RUNS / "aux_pair_20261220_162636_362506/sample_weights.csv"
SHA = "2b8a1da27511c84a2fdf216f8cacab0b6e8051151d610a492e2f9c148c1082fa"
sys.path.insert(0, str(ROOT / "pilot_selection"))
from training_weights import weighted_ce
from speaker_eval import evaluate as speaker_eval


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def prepare(check):
    require(hashlib.sha256(WEIGHTS.read_bytes()).hexdigest() == SHA, "辅助实验权重文件已变化")
    for p in [base.CONFIG, base.PROJECT/"model.py", base.PROJECT/"tDCF_python/eval_metrics.py"]:
        require(p.read_bytes() == (A/p.name).read_bytes(), f"与基线版本不一致 {p}")
    train = [r for r in base.protocol("train", False) if r[3] != "A06"]
    dev = base.protocol("dev", False)
    for name, rows in [("train", train), ("dev", dev)]:
        require(rows == [line.split() for line in (A/f"{name}.txt").read_text().splitlines()],
                f"{name} 名单与 A 组不一致")
    with WEIGHTS.open(encoding="utf-8-sig") as f:
        table = list(csv.DictReader(f))
    lookup = {r["id"]: r for r in table}
    require(len(lookup) == len(table) == len(train) == 21580, "权重文件行数或唯一性错误")
    weights = {k: {} for k in "BC"}
    for sp, uid, _, method, _ in train:
        row = lookup[uid]
        require((sp, method) == (row["speaker"], row["method"]), uid)
        for k in weights:
            w = float(row["weight_"+k])
            require(.5 <= w <= 1.5 and (method in ("A02","A05") or w == 1), uid)
            weights[k][uid] = w
    if check:
        # 确保测试中包含两种方案下实际改变权重的样本。
        sub = []
        for tag in ["-","A01","A02","A03","A04","A05"]:
            pool = [r for r in train if r[3] == tag]
            for k in "BC":
                sub += sorted(pool, key=lambda r: -abs(weights[k][r[1]]-1))[:4]
        train = [list(r) for r in dict.fromkeys(map(tuple, sub))]
        train = train[:len(train)//4*4]
        dev = base.protocol("dev", True)
    return train, dev, weights


def run_group(group, train, dev, w, epochs, folder, log):
    folder.mkdir()
    random.seed(base.SEED)
    np.random.seed(base.SEED)
    torch.manual_seed(base.SEED)
    net = base.RawNet(yaml.safe_load(base.CONFIG.read_text(encoding="utf8"))["model"],
                      base.DEVICE).to(base.DEVICE)
    optimizer = torch.optim.Adam(net.parameters(), lr=base.LR, weight_decay=base.WEIGHT_DECAY)
    order = train.copy()
    metrics = folder/"metrics.csv"
    metrics.write_text("epoch,train_loss,known_eer_pct,threshold,frr_pct,known_far_pct,"
                       "A06_eer_pct,A06_accepted,A06_far_pct,dev_eer_pct,order_sha256\n", encoding="utf8")
    for epoch in range(1, epochs+1):
        net.train()
        random.shuffle(order)
        digest = hashlib.sha256("\n".join(r[1] for r in order).encode()).hexdigest()
        losses = []
        for i, (x, y) in enumerate(base.batches(order, "train")):
            off = i*base.BATCH
            mult = [w[r[1]] for r in order[off:off+len(y)]]
            optimizer.zero_grad()
            loss = weighted_ce(net(x,y), y, mult)
            if not torch.isfinite(loss):
                raise ArithmeticError("loss 非有限值")
            loss.backward()
            optimizer.step()
            losses.append(loss.item())
            if i == 0 or (i+1)%200 == 0 or off+len(y) == len(order):
                log(f"{group} epoch={epoch}/{epochs} train={off+len(y)}/{len(order)} "
                    f"loss(last 200)={np.mean(losses[-200:]):.5f}")
        torch.save(net.state_dict(), folder/f"epoch_{epoch:02}.pth")
        final = epoch == epochs
        rows = dev if final else [r for r in dev if r[3] != "A06"]
        net.eval()
        scores = []
        with torch.inference_mode():
            for x,_ in base.batches(rows, "dev"):
                scores.extend(net(x,is_test=True)[:,1].cpu().tolist())
                if len(scores)%2000 == 0 or len(scores)==len(rows):
                    log(f"{group} dev={len(scores)}/{len(rows)}")
        require(len(scores)==len(rows) and np.isfinite(scores).all(), "验证分数异常")
        path = folder/f"dev_{epoch:02}.csv"
        with path.open("w", newline="") as f:
            writer = csv.writer(f)
            writer.writerow(["id","method","label","real_score"])
            writer.writerows([r[1],r[3],r[-1],s] for r,s in zip(rows,scores))
        result = base.evaluate(np.array([r[3] for r in rows]),np.array(scores),final)
        with metrics.open("a",newline="") as f:
            csv.writer(f).writerow([epoch,np.mean(losses),*result,digest])
        log(f"{group} epoch={epoch} mean_loss={np.mean(losses):.6f} known EER={result[0]:.5f}%")
        if final:
            log(f"{group} A06 EER={result[4]:.5f}% dev EER={result[7]:.5f}%")
    return path


def report(out, results, log):
    with (out/"comparison.csv").open("w",newline="",encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f,fieldnames=["group",*results["A"]])
        writer.writeheader()
        for group,r in results.items():
            writer.writerow(dict(group=group,**r))
    lines = ["开发集第5轮，以下均为百分比。分说话人校准的误拒与漏检需配对看。"]
    for g,r in results.items():
        lines.append(f"{g}  A06 EER {r['eer']:.4f}  固定误拒50条的漏检 {r['far50']:.4f}  "
                     f"分说话人漏检 {r['far']:.4f}  实际误拒 {r['frr']:.4f}  已见EER {r['known_eer']:.4f}")
    if "C" in results:
        c = results["C"]
        for g in "AB":
            r = results[g]
            passed = (c["far"] < r["far"] and c["frr"] <= r["frr"]+.5
                      and c["known_eer"] <= r["known_eer"]+.5)
            lines.append(f"C 对 {g} 初筛 " + ("通过" if passed else "未通过"))
            if c["frr"] > r["frr"]:
                lines.append(f"C 的实际误拒率高于 {g}，需结合固定误拒50条的漏检率复核。")
        lines.append("单种子开发集探索结果，不能据此断言稳定提升。")
    (out/"comparison.txt").write_text("\n".join(lines)+"\n",encoding="utf-8-sig")
    for line in lines:
        log(line)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    check = parser.parse_args().check
    epochs = 2 if check else 5
    kind = "weighted_BC_check" if check else "weighted_BC"
    out = RUNS/(kind+datetime.now().strftime("_%Y%m%d_%H%M%S_%f"))
    out.mkdir(parents=True)
    start = time.monotonic()

    def log(msg):
        line = f"[{time.monotonic()-start:.0f}s] {msg}"
        print(line, flush=True)
        with (out/"log.txt").open("a",encoding="utf8") as f:
            print(line,file=f)

    log(f"Results: {out}")
    try:
        train,dev,weights = prepare(check)
        log(f"{kind} train={len(train)} dev={len(dev)} epochs={epochs} each device={base.DEVICE}")
        cfg = json.loads((A/"run.json").read_text(encoding="utf8"))
        require((base.BATCH,base.LR,base.WEIGHT_DECAY,base.SEED,base.LENGTH,base.WEIGHTS)==
                tuple(cfg[k] for k in ("batch_size","lr","weight_decay","seed","samples","class_weights")),
                "参数与基线不一致")
        cfg.update(mode=kind,epochs=epochs,final_epoch=epochs,train_size=len(train),dev_size=len(dev),
                   torch=str(torch.__version__),device=base.DEVICE,baseline=A.name,
                   weights_source=str(WEIGHTS),weights_sha256=SHA,groups=["B","C"])
        (out/"run.json").write_text(json.dumps(cfg,indent=2),encoding="utf8")
        for p in [Path(__file__),Path(base.__file__),base.CONFIG,base.PROJECT/"model.py",
                  base.PROJECT/"tDCF_python/eval_metrics.py",WEIGHTS,
                  *(ROOT/"pilot_selection"/n for n in ("training_weights.py","speaker_eval.py","cm_rule.py"))]:
            shutil.copy2(p,out)
        for name,rows in [("train",train),("dev",dev)]:
            (out/(name+".txt")).write_text("".join(" ".join(r)+"\n" for r in rows),encoding="ascii")
        results = {"A":speaker_eval(A/"dev_05.csv")}
        require(abs(results["A"]["eer"]-39.40033)<.00001, "A组复核失败")
        for group in "BC":
            log(f"Start {group}  seed={base.SEED}  random initialization")
            path = run_group(group,train,dev,weights[group],epochs,out/group,log)
            if not check:
                results[group] = speaker_eval(path)
                report(out,results,log)
        def orders(g):
            with (out/g/"metrics.csv").open() as f:
                return [r["order_sha256"] for r in csv.DictReader(f)]
        require(orders("B")==orders("C"),"B/C 训练顺序不一致")
        log("CHECK only." if check else f"Done. {out/'comparison.txt'}")
    except Exception:
        log(traceback.format_exc())
        raise


if __name__=="__main__":
    main()
