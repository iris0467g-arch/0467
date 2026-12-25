
import numpy as np
import torch
import yaml
import matplotlib.pyplot as plt

from torch import Tensor, nn
from torchvision import transforms
from torch.utils.data import DataLoader, TensorDataset

import data_utils_LA
from model import RawNet

# 固定随机种子，方便复现实验
torch.manual_seed(42)
np.random.seed(42)

# 统一音频长度为 64600 个采样点
def pad_audio(x, max_len=64600):
    if len(x) >= max_len:
        return x[:max_len]

    repeats = max_len // len(x) + 1
    return np.tile(x, repeats)[:max_len]


audio_transform = transforms.Compose([
    lambda x: pad_audio(x),
    lambda x: Tensor(x)
])

print("1. 准备训练数据")

dataset = data_utils_LA.ASVDataset(
    database_path=r"D:\RawNetData\LA",
    protocols_path=(
        r"D:\RawNetData\LA\ASVspoof2019_LA_cm_protocols"
    ),
    is_train=True,
    sample_size=512,
    transform=audio_transform,
    feature_name="Raw_audio"
)

# 从抽样数据中分别选择两类语音
selected = {0: [], 1: []}

for i in range(len(dataset)):
    audio, label, _ = dataset[i]
    label = int(label)

    if label in selected and len(selected[label]) < 32:
        selected[label].append(audio.clone())

    if len(selected[0]) == 32 and len(selected[1]) == 32:
        break

print("spoof 样本数：", len(selected[0]))
print("bonafide 样本数：", len(selected[1]))

if len(selected[0]) < 32 or len(selected[1]) < 32:
    raise RuntimeError(
        "512条候选样本中未找到足够的两类语音，"
        "请将 sample_size 改为 1024 后重试。"
    )

# 合并并随机打乱
x = torch.stack(selected[0] + selected[1])
y = torch.tensor(
    [0] * 32 + [1] * 32,
    dtype=torch.long
)

perm = torch.randperm(len(y))
x = x[perm]
y = y[perm]

loader = DataLoader(
    TensorDataset(x, y),
    batch_size=4,
    shuffle=True,
    num_workers=0
)

print("训练样本总数：", len(y))
print("单批次大小：4")

# 初始化 RawNet2
print("2. 初始化 RawNet2")

device = "cuda" if torch.cuda.is_available() else "cpu"

with open("model_config_RawNet2.yaml", "r", encoding="utf-8") as f:
    config = yaml.safe_load(f)

model = RawNet(config["model"], device).to(device)

optimizer = torch.optim.Adam(
    model.parameters(),
    lr=0.0001,
    weight_decay=0.0001
)

# 两类样本数量相同，因此这里使用普通交叉熵
criterion = nn.CrossEntropyLoss()

print("运行设备：", device)
if device == "cuda":
    print("显卡：", torch.cuda.get_device_name(0))

# 训练 3 个 epoch
print("3. 开始训练")

num_epochs = 3
loss_history = []

for epoch in range(num_epochs):
    model.train()
    running_loss = 0.0
    sample_count = 0

    for batch_x, batch_y in loader:
        batch_x = batch_x.to(device)
        batch_y = batch_y.to(device)

        optimizer.zero_grad(set_to_none=True)

        logits = model(batch_x, batch_y)
        loss = criterion(logits, batch_y)

        if not torch.isfinite(loss):
            raise RuntimeError(
                "Loss 出现非有限数值，停止训练。"
            )

        loss.backward()
        optimizer.step()

        running_loss += loss.item() * batch_y.size(0)
        sample_count += batch_y.size(0)

    avg_loss = running_loss / sample_count
    loss_history.append(avg_loss)

    print(
        f"Epoch {epoch + 1}/{num_epochs} "
        f"- Loss: {avg_loss:.6f}"
    )

# 保存模型权重
checkpoint_path = "rawnet2_mini_checkpoint.pt"

torch.save(
    {
        "model_state_dict": model.state_dict(),
        "num_epochs": num_epochs,
        "class_mapping": {
            "spoof": 0,
            "bonafide": 1
        }
    },
    checkpoint_path
)

# 绘制并保存 Loss 曲线
plt.figure(figsize=(7, 4))
plt.plot(
    range(1, num_epochs + 1),
    loss_history,
    marker="o"
)
plt.xlabel("Epoch")
plt.ylabel("Training Loss")
plt.title("RawNet2 Mini Training")
plt.xticks(range(1, num_epochs + 1))
plt.grid(True, alpha=0.3)
plt.tight_layout()
plt.savefig("rawnet2_mini_loss.png", dpi=150)
plt.close()

print("4. 训练完成")
print("模型已保存：", checkpoint_path)
print("Loss 曲线已保存：rawnet2_mini_loss.png")
