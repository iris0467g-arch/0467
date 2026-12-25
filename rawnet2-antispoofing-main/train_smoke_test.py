
import numpy as np
import torch
import yaml
import data_utils_LA

from torch import Tensor, nn
from torchvision import transforms
from model import RawNet


def pad_audio(x, max_len=64600):
    """将音频裁剪或重复补齐到固定长度。"""
    if len(x) >= max_len:
        return x[:max_len]

    repeats = max_len // len(x) + 1
    return np.tile(x, repeats)[:max_len]


# 与官方训练代码相似的长度处理方式
audio_transform = transforms.Compose([
    lambda x: pad_audio(x),
    lambda x: Tensor(x)
])

print("1. 创建64条音频的测试数据集")

dataset = data_utils_LA.ASVDataset(
    database_path=r"D:\RawNetData\LA",
    protocols_path=(
        r"D:\RawNetData\LA\ASVspoof2019_LA_cm_protocols"
    ),
    is_train=True,
    sample_size=64,
    transform=audio_transform,
    feature_name="Raw_audio"
)

# 各找一条不同标签的真实音频
selected = {}

for i in range(len(dataset)):
    audio, label, meta = dataset[i]
    label = int(label)

    if label not in selected:
        selected[label] = audio
        print(f"找到标签 {label} 的音频，数据集索引：{i}")

    if 0 in selected and 1 in selected:
        break

if 0 not in selected or 1 not in selected:
    raise RuntimeError(
        "64条抽样音频没有同时包含两种标签，请检查抽样结果。"
    )

# 组成 batch：0=spoof，1=bonafide
x = torch.stack([selected[0], selected[1]], dim=0)
y = torch.tensor([0, 1], dtype=torch.long)

device = "cuda" if torch.cuda.is_available() else "cpu"
x = x.to(device)
y = y.to(device)

print("2. 加载 RawNet2")
with open("model_config_RawNet2.yaml", "r", encoding="utf-8") as f:
    config = yaml.safe_load(f)

model = RawNet(config["model"], device).to(device)
model.train()

optimizer = torch.optim.Adam(
    model.parameters(),
    lr=0.0001,
    weight_decay=0.0001
)

criterion = nn.CrossEntropyLoss(
    weight=torch.tensor([1.0, 9.0], device=device)
)

print("运行设备：", device)
print("输入形状：", tuple(x.shape))
print("标签：", y.tolist())

# 第一次前向计算
optimizer.zero_grad(set_to_none=True)
output = model(x, y)
loss = criterion(output, y)

print("输出形状：", tuple(output.shape))
print("Loss：", loss.item())

if not torch.isfinite(loss):
    raise RuntimeError("Loss 不是有限数值，请检查数据和模型。")

# 反向传播
loss.backward()

grad = next(
    (p.grad for p in model.parameters() if p.grad is not None),
    None
)

if grad is None:
    raise RuntimeError("未发现有效梯度，反向传播可能失败。")

print("梯度范数：", grad.norm().item())

# 更新一次模型参数
optimizer.step()

print("第一次参数更新成功！")
print("训练测试完成。")
