# LIT-Jung2022-AASIST · 时空图注意力反欺骗

- **Title**：AASIST: audio anti-spoofing using integrated spectro-temporal graph attention networks
- **Authors**：Jung J W, Heo H S, Tak H, et al.
- **Year**：2022
- **Venue**：Proceedings of the 2022 IEEE International Conference on Acoustics, Speech and Signal Processing (ICASSP). 2022: 6367-6371
- **DOI**：未核对（待核）
- **arXiv**：未报告（待核）
- **URL**：https://ieeexplore.ieee.org/document/9747766/
- **Status**：已读-方法对照（尚未在本地实现/复现）
- **Related runs**：无
- **Source**：audio_deepfake_docs/周一开题/正文与文献入口.md 文献[11]

## 一句话

在 RawGAT-ST 之后，把频谱片段与时间片段两类线索放进统一的图注意力网络联合建模；同时给出轻量化模型。

## 与本课题的关系

- 开题综述里用于说明：**检测依据既可能分布在局部频带内，也可能表现为跨时间片段的关联**（文献[11]）。
- 本课题当前主基线是 RawNet2，AASIST 处于"方法对照 / 后续可替换的更强结构"位置，尚未纳入 `experiments/`；若引入，须固定结构后再比较数据策略。
- 与 `LIT-Jung2025-SpoofCeleb` 同一作者组，后者把检测与 SASV 推向自然录制环境。

## 关键结论（来源文件）

- RawGAT-ST（文献[10]）分别构建频谱子图与时间子图，用图注意力寻找频带与时间片段间的关联；AASIST 进一步联合建模这两类线索，并给出轻量化模型（文献[11]）。
- 来源文件未给出 AASIST 的数值结果；本卡不摘录任何论文指标，避免编造。

## 待核对

- DOI、arXiv 编号与官方代码仓库地址（来源仅给 IEEE Xplore 文档页）。
- 论文原表在 ASVspoof 2019 LA 上的 EER 数值（需读原文）。
- 轻量化模型的参数规模与输入长度。