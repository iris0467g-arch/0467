# LIT-Tak2021-RawNet2 · 端到端反欺骗 RawNet2

- **Title**：End-to-end anti-spoofing with RawNet2
- **Authors**：Tak H, Patino J, Todisco M, et al.
- **Year**：2021
- **Venue**：Proceedings of the 2021 IEEE International Conference on Acoustics, Speech and Signal Processing (ICASSP). 2021: 6369-6373
- **DOI**：未核对（待核）
- **arXiv**：2011.01108
- **URL**：https://arxiv.org/abs/2011.01108
- **Status**：核心基线（已读，本地已复现）
- **Related runs**：full_20261218_190432_494285, full_20261218_192605_171039, holdout_A06_20261218_213743_969255, control_6_20261219_142706_542896, weighted_BC_20261220_170448_957158, weighted_selection_20261220_222927_324112
- **Source**：audio_deepfake_docs/周一开题/正文与文献入口.md 文献[9]

## 一句话

把原始波形直接送入端到端网络做真假判别，是 ASVspoof 2019 LA 上最常用的开源基线模型之一，本课题"研究内容一"的主干。

## 与本课题的关系

- 本文提供 RawNet2 的端到端结构（Sinc 滤波器组 + 残差卷积 + GRU + 分类层），本仓库参考本地 RawNet2 实现（`rawnet2-antispoofing-main`）在 ASVspoof 2019 LA dev 上做随机初始化基线（seed 42，5 epochs）。
- 本课题不追求改结构，而是**固定结构**后考察训练数据构成（完整六类 / 留出 A06 / 等量六类）与样本加权（B/C 配方）对检测结果的影响；这样数据策略的收益才不会被结构变化混淆。
- 研究内容二（指定说话人核验）的真实性支路也以 RawNet2 得分为输入。

## 关键结论（来源文件 + 本仓库证据）

- 开题综述定位：端到端方法把特征提取与分类放进同一训练过程，直接从语音波形学习真假判别信息（文献[9]）。
- 本仓库复现（dev，单种子 42）：完整六类 5 轮后 `dev_EER_percent` = 2.08%；留出 A06 组 A06 EER = 39.40%，等量六类组 A06 EER = 9.42%。详见 `agent-kb/params/model_rawnet2.md`。
- 证据边界：全部为 dev 预实验，eval（71,237 条）保留未用；A06 为事后选定难例；`check_*` 试跑不构成独立复验。

## 待核对

- DOI 与论文正式页码（来源文件给出页码 6369–6373，链接为 arXiv 2011.01108）。
- 论文原表中的官方 EER 数值（本卡未从原文摘录，需读原文后补）。