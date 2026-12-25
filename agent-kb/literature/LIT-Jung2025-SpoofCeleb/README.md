# LIT-Jung2025-SpoofCeleb · 自然录制环境下的语音深伪检测与 SASV 资源

- **Title**：SpoofCeleb: speech deepfake detection and SASV in the wild
- **Authors**：Jung J W, Wu Y, Wang X, et al.
- **Year**：2025
- **Venue**：IEEE Open Journal of Signal Processing, 2025, 6: 68-77
- **DOI**：未核对（待核）
- **arXiv**：未报告（待核）
- **URL**：https://mmai.io/pubs/pdfs/jung25e.pdf#page=1
- **Status**：待读-数据集与 SASV 评测
- **Related runs**：无
- **Source**：audio_deepfake_docs/周一开题/正文与文献入口.md 文献[6]

## 一句话

用自然录制环境语音构建的大规模合成语音资源，同时服务于语音深伪检测与防欺骗说话人核验（SASV），面向"in the wild"场景。

## 与本课题的关系

- 本课题研究内容二关注**指定说话人核验**（本人真实 / 其他人真实 / 冒充注册身份的伪造），SASV 是直接相关的任务框架；来源文件用本文说明 SASV 从挑战赛协议走向自然录制环境数据资源。
- 本课题当前本地预实验只在 ASVspoof 2019 LA dev（10 名注册者，asv05）上做，属实验室条件下的可行性分析；SpoofCeleb 属"若做真实场景/跨库扩展"的候选外部资源，尚未下载、未使用。
- 同段的 SASV 2022 挑战赛（文献[35]）给出统一试验协议与基线，可与本卡对照阅读。

## 关键结论（来源文件）

- 利用来自自然录制环境的语音训练 **23 种合成系统**，形成包含 **1,251 名说话人、超过 250 万条语音**的实验资源（文献[6]）。
- 任务覆盖：语音深伪检测（speech deepfake detection）与 SASV。
- 来源文件未给出本文的 EER 等数值结果；本卡不摘录任何论文指标。

## 待核对

- DOI、卷期页码与正式出版链接（来源给的是 mmai.io 的 PDF 链接，页码 68–77）。
- 数据许可、下载方式与是否含测试集标签。
- 论文中的评价协议（指标、划分、SASV 试验定义）。