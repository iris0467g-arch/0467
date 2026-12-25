"""RawNet2 全训练集基线的第一次运行。PyCharm 直接运行即可，默认 1 轮。
--check 仅用少量样本检查流程。--epochs N 从头训练 N 轮。
不会读取旧权重、历史分数或 eval 评估集。每次运行使用新的结果目录。
"""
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
    parser.add_argument("--epochs", type=int, default=1)
    args = parser.parse_args()
    if args.epochs < 1:
        parser.error("epochs 必须为正整数")
    random.seed(SEED)
    np.random.seed(SEED)
    torch.manual_seed(SEED)
    train, dev = [protocol(s, args.check) for s in ("train", "dev")]
    assert not ({r[0] for r in train} & {r[0] for r in dev})
    assert not ({r[1] for r in train} & {r[1] for r in dev})
    kind = "check" if args.check else "full"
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
               mode=kind, optimizer="Adam", lr=LR, weight_decay=WEIGHT_DECAY,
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
    tags = np.array([r[3] for r in dev])
    methods = sorted(set(tags)-{"-"})
    with (out/"metrics.csv").open("w", newline="") as file:
        csv.writer(file).writerow(["epoch","train_loss","dev_EER_percent"] + [m+"_EER_percent" for m in methods])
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
        net.eval()
        scores = []
        with torch.inference_mode():
            for i,(x,_) in enumerate(batches(dev, "dev"),1):
                scores.extend(net(x,is_test=True)[:,1].cpu().tolist())
                if i%500 == 0 or len(scores)==len(dev):
                    log(f"dev={len(scores)}/{len(dev)}")
        a = np.asarray(scores)
        assert len(a)==len(dev) and np.isfinite(a).all()
        with (out/f"dev_{epoch:02d}.csv").open("w", newline="") as file:
            writer = csv.writer(file)
            writer.writerow(["id","method","label","real_score"])
            for r,score in zip(dev,scores):
                writer.writerow([r[1],r[3],r[-1],score])

        # 三、比较总体和各方法的等错误率。所有分组共用相同的真人录音。
        def eer(mask):
            return round(100*float(compute_eer(a[tags=="-"],a[mask])[0]),5)
        overall = eer(tags!="-")
        by_method = [eer(tags==m) for m in methods]
        with (out/"metrics.csv").open("a", newline="") as file:
            csv.writer(file).writerow([epoch, np.mean(losses), overall]+by_method)
        log(f"epoch={epoch} dev EER={overall}%  {dict(zip(methods,by_method))}")
    log("Done. Smoke test only." if args.check else "Done. Development results only.")

if __name__ == "__main__":
    main()
