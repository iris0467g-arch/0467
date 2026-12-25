
from pathlib import Path
import numpy as np
from sklearn.metrics import roc_curve

# 已经生成的开发集预测分数
score_path = Path("dev_CM_scores.txt")

# 官方开发集标签文件
protocol_path = Path(
    r"D:\RawNetData\LA\ASVspoof2019_LA_cm_protocols"
    r"\ASVspoof2019.LA.cm.dev.trl.txt"
)

if not score_path.exists():
    raise FileNotFoundError(
        f"找不到预测分数文件：{score_path.resolve()}"
    )

if not protocol_path.exists():
    raise FileNotFoundError(
        f"找不到标签文件：{protocol_path}"
    )

# 读取预测分数：每行通常为“音频ID 分数”
scores = {}

with score_path.open("r", encoding="utf-8") as f:
    for line in f:
        parts = line.strip().split()
        if len(parts) < 2:
            continue

        utt_id = Path(parts[0]).stem
        scores[utt_id] = float(parts[1])

# 读取官方标签：bonafide=1，spoof=0
labels = {}

with protocol_path.open("r", encoding="utf-8") as f:
    for line in f:
        parts = line.strip().split()
        if len(parts) < 5:
            continue

        utt_id = Path(parts[1]).stem
        label_name = parts[-1].lower()

        if label_name == "bonafide":
            labels[utt_id] = 1
        elif label_name == "spoof":
            labels[utt_id] = 0

# 按音频ID对齐分数与标签
matched_ids = sorted(set(scores) & set(labels))

if not matched_ids:
    raise RuntimeError(
        "预测分数与官方标签没有匹配成功，请检查文件格式。"
    )

y_true = np.array([labels[k] for k in matched_ids])
y_score = np.array([scores[k] for k in matched_ids])

if len(np.unique(y_true)) != 2:
    raise RuntimeError("匹配后的数据没有同时包含两种标签。")

# 计算 ROC，并寻找 FAR 与 FRR 最接近的点
fpr, tpr, thresholds = roc_curve(
    y_true, y_score, pos_label=1
)

fnr = 1.0 - tpr
idx = np.nanargmin(np.abs(fpr - fnr))

eer = (fpr[idx] + fnr[idx]) / 2.0

print("=" * 42)
print("RawNet2 开发集评估")
print("匹配的音频数量：", len(matched_ids))
print("bonafide 数量：", int(np.sum(y_true == 1)))
print("spoof 数量：", int(np.sum(y_true == 0)))
print(f"EER（近似）: {eer * 100:.4f}%")
print(f"对应分数阈值：{thresholds[idx]:.6f}")
print("=" * 42)
