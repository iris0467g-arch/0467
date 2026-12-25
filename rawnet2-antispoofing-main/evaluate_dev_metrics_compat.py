
from pathlib import Path
import sys
import numpy as np

# 使用仓库自带的官方评估函数
ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "tDCF_python"))
import eval_metrics as em

# 文件路径
cm_score_file = ROOT / "dev_CM_scores.txt"
protocol_file = (
    Path(r"D:\RawNetData\LA\ASVspoof2019_LA_cm_protocols")
    / "ASVspoof2019.LA.cm.dev.trl.txt"
)
asv_score_file = (
    ROOT / "tDCF_python" / "ASV_scores"
    / "ASVspoof2019.LA.asv.dev.gi.trl.scores.txt"
)

for path in [cm_score_file, protocol_file, asv_score_file]:
    if not path.is_file():
        raise FileNotFoundError(f"找不到文件：{path}")

# 1. 读取 CM 分数（开发集文件通常为：音频ID 分数）
cm_scores = {}
with cm_score_file.open("r", encoding="utf-8") as f:
    for line in f:
        parts = line.strip().split()
        if len(parts) >= 2:
            utt_id = Path(parts[0]).stem
            cm_scores[utt_id] = float(parts[1])

# 2. 读取官方开发集标签并对齐分数
bonafide_cm = []
spoof_cm = []
matched = 0

with protocol_file.open("r", encoding="utf-8") as f:
    for line in f:
        parts = line.strip().split()
        if len(parts) < 5:
            continue

        utt_id = Path(parts[1]).stem
        label = parts[-1].lower()

        if utt_id not in cm_scores:
            continue

        score = cm_scores[utt_id]
        matched += 1

        if label == "bonafide":
            bonafide_cm.append(score)
        elif label == "spoof":
            spoof_cm.append(score)

bonafide_cm = np.asarray(bonafide_cm, dtype=float)
spoof_cm = np.asarray(spoof_cm, dtype=float)

if len(bonafide_cm) == 0 or len(spoof_cm) == 0:
    raise RuntimeError("未能匹配到两类 CM 分数，请检查分数与标签文件。")

# 3. 读取官方 ASV 参考分数：三列分别为 ID、标签、分数
asv_data = np.atleast_2d(
    np.genfromtxt(asv_score_file, dtype=str)
)
if asv_data.shape[1] < 3:
    raise RuntimeError("ASV 分数文件格式不符合预期，至少应有三列。")

asv_keys = asv_data[:, 1]
asv_scores = asv_data[:, 2].astype(float)

tar_asv = asv_scores[asv_keys == "target"]
non_asv = asv_scores[asv_keys == "nontarget"]
spoof_asv = asv_scores[asv_keys == "spoof"]

if min(len(tar_asv), len(non_asv), len(spoof_asv)) == 0:
    raise RuntimeError("ASV 分数文件中缺少 target、nontarget 或 spoof 类别。")

# 4. 用仓库中的评估函数计算 EER 和 min t-DCF
eer_asv, asv_threshold = em.compute_eer(tar_asv, non_asv)
eer_cm = em.compute_eer(bonafide_cm, spoof_cm)[0]

Pfa_asv, Pmiss_asv, Pmiss_spoof_asv = (
    em.obtain_asv_error_rates(
        tar_asv, non_asv, spoof_asv, asv_threshold
    )
)

Pspoof = 0.05
cost_model = {
    "Pspoof": Pspoof,
    "Ptar": (1 - Pspoof) * 0.99,
    "Pnon": (1 - Pspoof) * 0.01,
    "Cmiss_asv": 1,
    "Cfa_asv": 10,
    "Cmiss_cm": 1,
    "Cfa_cm": 10,
}

tdcf_curve, _ = em.compute_tDCF(
    bonafide_cm,
    spoof_cm,
    Pfa_asv,
    Pmiss_asv,
    Pmiss_spoof_asv,
    cost_model,
    False,
)
min_tDCF = float(np.min(tdcf_curve))

# 5. 输出结果
print("=" * 48)
print("ASVspoof 2019 LA 开发集评估")
print("匹配的 CM 音频数量：", matched)
print("bonafide 数量：", len(bonafide_cm))
print("spoof 数量：", len(spoof_cm))
print(f"ASV EER：{eer_asv * 100:.6f}%")
print(f"CM EER：{eer_cm * 100:.6f}%")
print(f"min t-DCF：{min_tDCF:.9f}")
print("=" * 48)
