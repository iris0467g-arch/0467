"""A05 留出实验。默认固定训练五轮，仅最后一轮评估 A05。--check 做一轮小样本检查。"""
from collections import Counter
import argparse
import csv
import json
import random
import shutil
import sys
import time
from datetime import datetime
from pathlib import Path

import numpy as np
import soundfile as sf
import torch
import yaml

PROJECT = Path("D:/Research/rawnet2-antispoofing-main")
DATA = Path("D:/RawNetData/LA")
sys.path.insert(0, str(PROJECT))
from model import RawNet
from tDCF_python.eval_metrics import compute_eer

# 只用模型定义和网络结构参数。训练参数参考本地 main.py，批量适配笔记本。
SEED = 42
BATCH = 4
LENGTH = 64600
LR = 0.0001
WEIGHT_DECAY = 0.0001
WEIGHTS = [1., 9.]  # 0 为伪造，1 为真人
CONFIG = PROJECT / "model_config_RawNet2.yaml"
DEVICE = "cuda" if torch.cuda.is_available() else "cpu"


def protocol(split, check):
    suffix = {"train": "train.trn", "dev": "dev.trl"}[split]
    path = DATA / "ASVspoof2019_LA_cm_protocols" / f"ASVspoof2019.LA.cm.{suffix}.txt"
    rows = [line.split() for line in path.read_text().splitlines() if line.strip()]
    expected = {"train": (25380, 2580), "dev": (24844, 2548)}[split]
    assert (len(rows), sum(row[-1] == "bonafide" for row in rows)) == expected
    assert len({row[1] for row in rows}) == len(rows)
    assert all(len(row)==5 and row[-1] in ("bonafide","spoof") for row in rows)
    if check:
        # 从每类选少数记录，检查完整的读音频、训练、保存、打分及分组计算路径。
        return [r for tag in ["-","A01","A02","A03","A04","A05","A06"]
                for r in [x for x in rows if x[3]==tag][:4]]
    return rows


def batches(rows, split):
    for i in range(0, len(rows), BATCH):
        block = rows[i:i+BATCH]
        waves, labels = [], []
        for speaker, key, _, method, label in block:
            path = DATA / f"ASVspoof2019_LA_{split}/flac" / (key + ".flac")
            x, sr = sf.read(path, dtype="float32")
            if sr != 16000 or x.ndim != 1 or not len(x) or not np.isfinite(x).all():
                raise ValueError(f"音频异常：{path}")
            waves.append(np.resize(x, LENGTH))  # 过长截断，过短循环补齐
            labels.append(int(label == "bonafide"))
        yield torch.from_numpy(np.stack(waves)).to(DEVICE), torch.tensor(labels, device=DEVICE)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    args.epochs = 1 if args.check else 5
    random.seed(SEED)
    np.random.seed(SEED)
    torch.manual_seed(SEED)
    train, dev = [protocol(s, args.check) for s in ("train", "dev")]
    assert not ({r[0] for r in train} & {r[0] for r in dev})
    assert not ({r[1] for r in train} & {r[1] for r in dev})
    train = [r for r in train if r[3] != "A05"]
    known = [r for r in dev if r[3] != "A05"]
    for rows, real, fake, count in [(train,2580,3800,5),(dev,2548,3716,6)]:
        expected = {"-": real, **{f"A{i:02}": fake for i in range(1,7) if count==6 or i!=5}}
        if args.check:
            expected = dict.fromkeys(expected, 4)
        if Counter(r[3] for r in rows) != expected or any(
                (r[3]=="-") != (r[-1]=="bonafide") for r in rows):
            raise ValueError("协议类别或标签异常")
    kind = "holdout_A05_check" if args.check else "holdout_A05"
    out = Path("D:/Research/audio_deepfake_detection") / "baseline_runs" / (kind + datetime.now().strftime("_%Y%m%d_%H%M%S_%f"))
    out.mkdir(parents=True)
    start = time.monotonic()

    def log(msg):
        line = f"[{time.monotonic()-start:.0f}s] {msg}"
        print(line, flush=True)
        with (out/"log.txt").open("a", encoding="utf8") as file:
            print(line, file=file)

    log(f"{kind}  random initialization  train={len(train)}  dev={len(dev)}  device={DEVICE}")
    log(f"Results: {out}")
    cfg = dict(seed=SEED, epochs=args.epochs, train_size=len(train), dev_size=len(dev),
               mode=kind, threshold_source="dev bonafide + attacks excluding A05", final_epoch=args.epochs, optimizer="Adam", lr=LR, weight_decay=WEIGHT_DECAY,
               batch_size=BATCH, samples=LENGTH, class_weights=WEIGHTS, torch=str(torch.__version__),
               device=DEVICE, data=str(DATA), model_dir=str(PROJECT))
    (out/"run.json").write_text(json.dumps(cfg, indent=2), encoding="utf8")
    for src in [Path(__file__), CONFIG, PROJECT/"model.py", PROJECT/"tDCF_python/eval_metrics.py"]:
        shutil.copy2(src, out)
    for split, rows in [("train",train), ("dev",dev)]:
        (out/f"{split}.txt").write_text("".join(" ".join(r)+"\n" for r in rows), encoding="ascii")

    net = RawNet(yaml.safe_load(CONFIG.read_text(encoding="utf8"))["model"], DEVICE).to(DEVICE)
    optimizer = torch.optim.Adam(net.parameters(), lr=LR, weight_decay=WEIGHT_DECAY)
    criterion = torch.nn.CrossEntropyLoss(weight=torch.tensor(WEIGHTS, device=DEVICE))
    fields = ["epoch","train_loss","known_EER_percent","threshold","known_FRR_percent",
              "known_FAR_percent","A05_EER_percent","A05_accepted","A05_FAR_percent","dev_EER_percent"]
    with (out/"metrics.csv").open("w", newline="") as file:
        csv.writer(file).writerow(fields)
    for epoch in range(1, args.epochs+1):
        # 一、训练阶段。只有 train 语音参与梯度计算和参数更新。
        net.train()
        random.shuffle(train)
        losses = []
        for i, (x, y) in enumerate(batches(train, "train"),1):
            optimizer.zero_grad()
            loss = criterion(net(x,y),y)
            if not torch.isfinite(loss):
                raise ArithmeticError("loss 非有限值")
            loss.backward()
            optimizer.step()
            losses.append(loss.item())
            if i == 1 or i % 200 == 0 or i*BATCH >= len(train):
                log(f"epoch={epoch} train={min(i*BATCH,len(train))}/{len(train)} loss(last 200)={np.mean(losses[-200:]):.5f}")
        torch.save(net.state_dict(), out/f"epoch_{epoch:02d}.pth")

        # 二、开发集评分。模型在评估模式下不更新参数，分数越大越倾向真人。
        final = epoch == args.epochs
        rows = dev if final else known
        tags = np.array([r[3] for r in rows])
        net.eval()
        scores = []
        with torch.inference_mode():
            for i,(x,_) in enumerate(batches(rows, "dev"),1):
                scores.extend(net(x,is_test=True)[:,1].cpu().tolist())
                if i%500 == 0 or len(scores)==len(rows):
                    log(f"dev={len(scores)}/{len(rows)}")
        a = np.asarray(scores)
        assert len(a)==len(rows) and np.isfinite(a).all()
        with (out/f"dev_{epoch:02d}.csv").open("w", newline="") as file:
            writer = csv.writer(file)
            writer.writerow(["id","method","label","real_score"])
            for r,score in zip(rows,scores):
                writer.writerow([r[1],r[3],r[-1],score])

        result = evaluate(tags, a, final)
        with (out/"metrics.csv").open("a", newline="") as file:
            csv.writer(file).writerow([epoch, np.mean(losses), *result])
        log(f"epoch={epoch} known EER={result[0]:.5f}% threshold={result[1]:.9g}")
        if final:
            log(f"A05 EER={result[4]:.5f}% accepted={result[5]} FAR={result[6]:.5f}% dev EER={result[7]:.5f}%")
    log("Done. Smoke test only." if args.check else "Done. Development results only.")


def evaluate(tags, scores, final=True):
    real = scores[tags=="-"]
    seen = scores[(tags!="-") & (tags!="A05")]
    eer, threshold = compute_eer(real, seen)
    # 真人分数严格大于阈值才接受。另报实际错误率以反映同分样本。
    result = [100*eer, threshold, 100*np.mean(real<=threshold), 100*np.mean(seen>threshold)]
    if not final:
        return result + [""]*4
    held = scores[tags=="A05"]
    accepted = int(np.sum(held>threshold))
    return result + [100*compute_eer(real, held)[0], accepted, 100*accepted/len(held),
                     100*compute_eer(real, scores[tags!="-"])[0]]


if __name__ == "__main__":
    main()
