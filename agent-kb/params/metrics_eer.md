# EER（等错误率）指标参数卡

状态：已核对口径来源：`cases/research/validate_audio.py`、`docs/RUNS.md §4`、`audio_deepfake_docs/首轮实验记录.md`、`rawnet2_experiment_summary_20261220.md`

## 1. 定义

EER（Equal Error Rate，等错误率）：把分数阈值从高到低扫一遍，找到"误拒率（FRR）≈ 误接受率（FAR）"的交点，该点的错误率即 EER。**越低越好**。

- 本仓库统一单位：**百分数（%）**，取值 0–100。`validate_audio.py` 对超出 0–100 的指标判 FAIL。
- 方向：得分越高越像真人；阈值 = 真人类得分阈值。
- 百分数与小数：写 `2.08` 表示 2.08%，不写 `0.0208`。registry 里带 `_percent` 后缀的键均为百分数。

## 2. 本仓库使用的指标键

| 键 | 含义 | 口径 |
|---|---|---|
| `dev_EER_percent` | 开发集总体 EER | 全部 2,548 真人 + 22,296 伪造（六类合并）的分数一起算 |
| `A0x_EER_percent`（x=1..6） | 第 x 类方法的分组 EER | 该类 3,716 条伪造 + **全部** 2,548 真人，单独找交点 |
| `known_EER_percent` / `known_5_EER_percent` | 已见五类合并 EER | A01–A05 伪造合并 + 全部真人 |
| `dev_known_pooled_EER_percent` 等 | 合并 EER | 合并分数后计算，不是各组 EER 的算术平均 |
| 固定误拒漏检率 | 固定误拒 50 条（全部 2,548 真人）时，A06 漏检比例 | 诊断用；与 EER 不同口径 |
| 分说话人漏检率 | 同时有真假的 10 位说话人分两半，交替用一半真人校准阈值（误拒上限 2%），在另一半测 | 诊断用，换人后实际误拒可超过 2% |

> 分组 EER 各自重找交点 → 分组 EER 的加权平均 ≠ 总体 EER；合并 EER 与分组 EER 不能互相换算。

## 3. 本仓库真实数值（seed 42，第 5 轮，dev，单位 %）

| 组别 | 已见合并 EER | A06 EER | 总体 EER | 固定误拒 50 条时 A06 漏检率 |
|---|---:|---:|---:|---:|
| 完整六类（`full_20261218_192605_171039`） | 1.42 | 3.06 | 2.08 | 7.19 |
| 留出 A06（`holdout_A06_20261218_213743_969255`） | 1.96 | 39.40 | 11.62 | 89.10 |
| 等量六类（`control_6_20261219_142706_542896`） | 6.72 | 9.42 | 7.18 | 28.28 |

首轮 1 epoch（`full_20261218_190432_494285`）：`dev_EER_percent` = 12.6382。

## 4. 使用规则（红线）

1. 报告主指标时必须同时写清：数据集/划分（dev）、轮次（第 5 轮）、seed（42）、样本数、是否单种子。
2. **`threshold_source` 不允许是 test / eval**：阈值只能在 dev / train 上选。`validate_audio.py` 见 `test`、`eval` 字样直接 FAIL。
3. `seed_count < 3` 只能叫"单种子预实验"，不得报 mean±std，不得写"显著优于"。
4. 不同 `split_protocol` 或 `split_hash` 的 run 不可直接排名；工作台对比页会红警。
5. EER 的改进必须同时看：已知五类是否变差、误拒/漏检计数、分组差异是否被合并指标掩盖（例：C 组相对 A 组 A06 EER 低 1.96 个百分点，但分说话人只少漏 6 条、多误拒 57 条真人 → 不算稳定收益）。
6. 选参数只用 dev；`eval` 保留到最终方法定型后一次性使用。

## 5. 代码位置

- 计算：`伪造音频检测/eval_metrics.py`（本机，未纳入公开仓库）。
- 校验：`cases/research/validate_audio.py`（检查 0–100、`threshold_source`、`seed_count`、`per_class`、capture 哈希）。
- 逐轮曲线：`metrics.csv` → `plot_profiles.py` → `figures/epoch_eer.png`（带 `provenance.json`）。