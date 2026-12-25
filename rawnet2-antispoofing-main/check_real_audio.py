
import numpy as np
import soundfile as sf
import torch
import yaml
from model import RawNet

# 真实音频及其官方标签
audio_path = (
    r"D:\RawNetData\LA\ASVspoof2019_LA_train"
    r"\flac\LA_T_1000137.flac"
)
true_label = "spoof"

# 读取真实语音
audio, sample_rate = sf.read(audio_path, dtype="float32")

if audio.ndim > 1:
    audio = audio.mean(axis=1)

if sample_rate != 16000:
    raise ValueError(f"采样率不是 16000 Hz：{sample_rate}")

original_length = len(audio)
target_length = 64600

# 模仿官方 main.py 的长度处理方式
if original_length < target_length:
    repeats = target_length // original_length + 1
    audio = np.tile(audio, repeats)[:target_length]
else:
    audio = audio[:target_length]

print("真实音频标签：", true_label)
print("原始采样点数：", original_length)
print("处理后采样点数：", len(audio))

# 初始化 RawNet2
device = "cuda" if torch.cuda.is_available() else "cpu"

with open("model_config_RawNet2.yaml", "r", encoding="utf-8") as f:
    config = yaml.safe_load(f)

model = RawNet(config["model"], device).to(device)
model.eval()

# 转成模型输入张量：[batch_size, 采样点数]
x = torch.from_numpy(audio.copy()).unsqueeze(0).to(device)

# 官方数据加载代码中：spoof=0，bonafide=1
y = torch.tensor([0], dtype=torch.long, device=device)

with torch.inference_mode():
    logits = model(x, y)
    probabilities = torch.softmax(logits, dim=1)

print("运行设备：", device)
print("模型输入形状：", tuple(x.shape))
print("模型输出形状：", tuple(logits.shape))
print("原始输出分数：", logits.cpu().numpy())
print("归一化分数 [spoof, bonafide]：")
print(probabilities.cpu().numpy())

print("真实音频前向计算完成")
