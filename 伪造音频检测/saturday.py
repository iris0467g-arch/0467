"""在 PyCharm 直接运行本文件。--check 只验证两个批次。实验只读取原始数据和模型定义。"""
from pathlib import Path
import csv
import random
import shutil
import sys
import time

import numpy as np
import soundfile as sf
import torch
import yaml

# 1. 本次仅借用 RawNet2 的网络结构，无需加载任何旧检查点或得分。
base = Path("D:/Research/rawnet2-antispoofing-main")
root = Path("D:/RawNetData/LA")
sys.path.insert(0, str(base))
from model import RawNet

check = "--check" in sys.argv
out = Path("D:/Research/audio_deepfake_detection") / (("check_" if check else "practice_") + time.strftime("%Y%m%d_%H%M%S"))
out.mkdir()
seed, batch_size, lr, samples = 42, 4, 0.0001, 64600
random.seed(seed)
np.random.seed(seed)
torch.manual_seed(seed)
device = "cuda" if torch.cuda.is_available() else "cpu"
for p in [Path(__file__), base / "model.py", base / "model_config_RawNet2.yaml"]:
    shutil.copy2(p, out)

def log(message):
    print(message, flush=True)
    with open(out / "log.txt", "a", encoding="utf-8") as file:
        print(message, file=file)

def subset(split, n):
    """按协议第5列标签，在每个集合抽取 n 条真人和 n 条伪造，保存抽样名单。"""
    protocol = next(root.glob("*cm_protocols/*" + split + "*"))
    rows = [line.split() for line in protocol.read_text().splitlines()]
    selected = []
    for label in ["bonafide", "spoof"]:
        selected.extend(random.sample([row for row in rows if row[-1] == label], n))
    random.shuffle(selected)
    (out / (split + ".txt")).write_text("\n".join(" ".join(row) for row in selected))
    return selected

def batches(split, rows):
    """同一批的波形需要等长。np.resize 会截短长样本或循环补齐短样本。"""
    for i in range(0, len(rows), batch_size):
        group = rows[i:i + batch_size]
        waveforms = []
        for row in group:
            path = root / ("ASVspoof2019_LA_" + split) / "flac" / (row[1] + ".flac")
            audio, sr = sf.read(path, dtype="float32")
            assert sr == 16000 and audio.ndim == 1 and len(audio) > 0
            waveforms.append(np.resize(audio, samples))
        x = torch.from_numpy(np.stack(waveforms)).to(device)
        y = torch.tensor([int(row[-1] == "bonafide") for row in group], device=device)
        yield x, y

# 2. 本地配置文件只提供 model 段；下列设置决定实际训练参数与数据。
train = subset("train", 4 if check else 512)
dev = subset("dev", 4 if check else 256)
assert not ({r[0] for r in train} & {r[0] for r in dev})
assert not ({r[1] for r in train} & {r[1] for r in dev})
log(f"Random initialization, seed={seed}, device={device}, torch={torch.__version__}, train={len(train)}, dev={len(dev)}, batch={batch_size}, epochs=1, Adam lr={lr}, samples={samples}")
model_cfg = yaml.safe_load((base / "model_config_RawNet2.yaml").read_text(encoding="utf8"))["model"]
net = RawNet(model_cfg, device).to(device)
opt = torch.optim.Adam(net.parameters(), lr=lr)
start = time.monotonic()

# 3. 一轮训练，每个批次都计算分类损失、求梯度并更新参数。
net.train()
losses = []
with open(out / "loss.csv", "w", newline="") as file:
    writer = csv.writer(file)
    writer.writerow(["step", "loss"])
    for i, (x, y) in enumerate(batches("train", train), 1):
        opt.zero_grad()
        loss = torch.nn.functional.cross_entropy(net(x), y)
        assert torch.isfinite(loss)
        loss.backward()
        opt.step()
        losses.append(loss.item())
        writer.writerow([i, losses[-1]])
        if i % 32 == 0 or i <= 2:
            log(f"step {i}, batch loss {loss.item():.5f}, last up to 32 mean {np.mean(losses[-32:]):.5f}")
if not check:
    torch.save(net.state_dict(), out / "epoch1.pth")

# 4. 切换为评估模式，从每条样本的两个类别输出中选择第1列（索引从0开始，真人标签是1）。
net.eval()
scores = []
with torch.no_grad():
    for x, _ in batches("dev", dev):
        scores.extend(net(x, is_test=True)[:, 1].cpu().tolist())
assert np.isfinite(scores).all() and len(dev) == len(scores)
with open(out / "scores.csv", "w", newline="") as file:
    writer = csv.writer(file)
    writer.writerow(["id", "label", "score", "attack"])
    for row, value in zip(dev, scores):
        writer.writerow([row[1], row[-1], value, row[3]])

# 5. 在开发子集遍历阈值。分数达到阈值就接受。寻找两类错误率最接近的点。
if not check:
    real = np.array([row[-1] == "bonafide" for row in dev])
    a = np.array(scores)
    points = [((a[real] < t).mean(), (a[~real] >= t).mean(), t) for t in np.r_[np.unique(a), np.inf]]
    fr, fa, threshold = min(points, key=lambda z: abs(z[0] - z[1]))
    log(f"Practice subset EER approx {50*(fr+fa):.4f}% (not full baseline)")
    log(f"threshold {threshold:.9f}, rejected real {sum(a[real]<threshold)}, accepted fake {sum(a[~real]>=threshold)}")
log(f"Done: {out.name}, elapsed {time.monotonic()-start:.1f}s")
