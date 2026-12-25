
import numpy as np
import torch
from torch.utils.data import DataLoader
from torchvision import transforms
from torch import Tensor

import data_utils_LA


def pad_audio(x, max_len=64600):
    """把音频补齐或截断到固定长度。"""
    x_len = x.shape[0]

    if x_len >= max_len:
        return x[:max_len]

    repeats = int(max_len / x_len) + 1
    return np.tile(x, repeats)[:max_len]


# 与官方 main.py 类似的音频长度处理
audio_transform = transforms.Compose([
    lambda x: pad_audio(x),
    lambda x: Tensor(x)
])

print("正在创建小规模训练集...")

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

print("选取的音频数量：", len(dataset))
all_labels = [
    int(dataset[i][1])
    for i in range(len(dataset))
]

print("16条样本的标签：", all_labels)
print("spoof（0）数量：", all_labels.count(0))
print("bonafide（1）数量：", all_labels.count(1))

# 只读取一个 batch，不进行训练
loader = DataLoader(
    dataset,
    batch_size=4,
    shuffle=False,
    num_workers=0
)

x, y, meta = next(iter(loader))

print("音频张量形状：", tuple(x.shape))
print("标签张量形状：", tuple(y.shape))
print("标签内容：", y.tolist())
print("音频数据类型：", x.dtype)
print("音频中是否存在 NaN：", torch.isnan(x).any().item())
print("第一批音频文件名：", list(meta[1]))

print("小规模数据加载测试完成")
