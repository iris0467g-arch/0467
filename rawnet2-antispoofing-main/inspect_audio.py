
from pathlib import Path

import numpy as np
import soundfile as sf
import matplotlib.pyplot as plt

# ASVspoof 2019 LA 训练集的真实音频目录
data_dir = Path(
    r"D:\RawNetData\LA\ASVspoof2019_LA_train\flac"
)

# 找到第一条音频
audio_files = sorted(data_dir.glob("*.flac"))

if not audio_files:
    raise FileNotFoundError(
        f"没有找到 FLAC 文件：{data_dir}"
    )

audio_path = audio_files[0]

# 读取音频
audio, sample_rate = sf.read(
    str(audio_path),
    dtype="float32"
)

# 如果是多声道，转换为单声道
if audio.ndim > 1:
    audio = audio.mean(axis=1)

# 计算音频时长
duration = len(audio) / sample_rate

print("=" * 40)
print("音频文件：", audio_path.name)
print("采样率：", sample_rate, "Hz")
print("采样点数：", len(audio))
print("音频时长：", round(duration, 3), "秒")
print("振幅最小值：", float(audio.min()))
print("振幅最大值：", float(audio.max()))
print("=" * 40)

# 绘制波形图
time_axis = np.arange(len(audio)) / sample_rate

plt.figure(figsize=(12, 4))
plt.plot(time_axis, audio, linewidth=0.5)
plt.xlabel("Time (seconds)")
plt.ylabel("Amplitude")
plt.title(f"ASVspoof 2019 LA - {audio_path.name}")
plt.grid(True, alpha=0.3)
plt.tight_layout()

# 保存波形图
output_path = Path("first_audio_waveform.png")
plt.savefig(output_path, dpi=150)

print("波形图已保存到：", output_path.resolve())

plt.show()
